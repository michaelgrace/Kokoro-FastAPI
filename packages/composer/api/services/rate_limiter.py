"""
Rate Limiting Service

Implements 3-tier rate limiting:
1. Per-User Limits (prevent individual abuse)
2. Per-URL Limits (prevent hammering same playlist)
3. Global Limits (protect IP from YouTube throttling)

Admin users bypass limits by queueing requests instead of blocking.
"""
from __future__ import annotations
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_

from ..models import RateLimit, AdminQueue
from ..config import settings
import logging


class RateLimitExceeded(Exception):
    """Raised when rate limit is exceeded"""
    def __init__(self, message: str, resets_in_minutes: int, limit_type: str):
        self.message = message
        self.resets_in_minutes = resets_in_minutes
        self.limit_type = limit_type
        super().__init__(self.message)


class RateLimiterService:
    def __init__(self, db: Session):
        self.db = db
        self.logger = logging.getLogger(__name__)
    
    def _hash_url(self, url: str) -> str:
        """Hash URL for consistent lookup"""
        return hashlib.sha256(url.encode('utf-8')).hexdigest()[:32]
    
    def _get_or_create_limit(
        self, 
        user_id: Optional[str],
        resource_type: str,
        resource_key: Optional[str],
        window_type: str
    ) -> Tuple[RateLimit, bool]:
        """
        Get or create rate limit record for current window.
        
        Returns:
            Tuple of (RateLimit, is_new)
        """
        now = datetime.utcnow()
        
        # Define window boundaries
        if window_type == 'hour':
            window_start = now.replace(minute=0, second=0, microsecond=0)
            window_end = window_start + timedelta(hours=1)
        else:  # day
            window_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            window_end = window_start + timedelta(days=1)
        
        # Try to find existing record
        stmt = select(RateLimit).where(
            and_(
                RateLimit.user_id == user_id if user_id else RateLimit.user_id.is_(None),
                RateLimit.resource_type == resource_type,
                RateLimit.resource_key == resource_key if resource_key else RateLimit.resource_key.is_(None),
                RateLimit.window_start == window_start,
                RateLimit.window_type == window_type
            )
        )
        
        result = self.db.execute(stmt).scalar_one_or_none()
        
        if result:
            return result, False
        
        # Create new record
        new_limit = RateLimit(
            user_id=user_id,
            resource_type=resource_type,
            resource_key=resource_key,
            count=0,
            window_start=window_start,
            window_end=window_end,
            window_type=window_type
        )
        self.db.add(new_limit)
        self.db.flush()
        
        return new_limit, True
    
    def _check_limit(
        self,
        user_id: Optional[str],
        resource_type: str,
        resource_key: Optional[str],
        window_type: str,
        max_count: int,
        increment: int = 1
    ) -> Tuple[bool, int, int]:
        """
        Check if limit would be exceeded and increment if not.
        
        Returns:
            Tuple of (allowed, current_count, resets_in_minutes)
        """
        limit_record, is_new = self._get_or_create_limit(
            user_id, resource_type, resource_key, window_type
        )
        
        current_count = limit_record.count
        new_count = current_count + increment
        
        # Calculate reset time
        now = datetime.utcnow()
        resets_in = limit_record.window_end - now
        resets_in_minutes = int(resets_in.total_seconds() / 60)
        
        # Check if would exceed
        if new_count > max_count:
            return False, current_count, resets_in_minutes
        
        # Increment count
        limit_record.count = new_count
        limit_record.updated_at = now
        self.db.flush()
        
        return True, new_count, resets_in_minutes
    
    def check_query_limits(
        self, 
        url: str, 
        user_id: str = "default", 
        is_admin: bool = False
    ) -> Dict[str, Any]:
        """
        Check all query rate limits (per-user, per-URL, global).
        
        Args:
            url: The playlist/channel URL
            user_id: User identifier
            is_admin: Whether user is admin (bypass with queueing)
        
        Returns:
            Dict with status and limit info
        
        Raises:
            RateLimitExceeded: If limit exceeded and not admin
        """
        url_hash = self._hash_url(url)
        
        # Check per-user limit (hourly)
        user_allowed, user_count, user_resets = self._check_limit(
            user_id=user_id,
            resource_type='query',
            resource_key=None,
            window_type='hour',
            max_count=settings.user_max_queries_per_hour
        )
        
        if not user_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                self.logger.info(f"Admin user {user_id} exceeded query limit, queueing request")
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Request queued (rate limit: {settings.user_max_queries_per_hour} queries/hour)",
                    'resets_in_minutes': user_resets
                }
            
            raise RateLimitExceeded(
                f"Rate limit exceeded: {settings.user_max_queries_per_hour} queries per hour (resets in {user_resets} minutes)",
                resets_in_minutes=user_resets,
                limit_type='user_query_hourly'
            )
        
        # Check per-URL limit (hourly)
        url_allowed, url_count, url_resets = self._check_limit(
            user_id=None,
            resource_type='query',
            resource_key=url_hash,
            window_type='hour',
            max_count=settings.url_max_queries_per_hour
        )
        
        if not url_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                self.logger.info(f"URL {url_hash} exceeded query limit, queueing request")
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Request queued (rate limit: {settings.url_max_queries_per_hour} queries/hour for this URL)",
                    'resets_in_minutes': url_resets
                }
            
            raise RateLimitExceeded(
                f"Rate limit exceeded: {settings.url_max_queries_per_hour} queries per hour for this playlist/channel (resets in {url_resets} minutes)",
                resets_in_minutes=url_resets,
                limit_type='url_query_hourly'
            )
        
        # Check per-URL limit (daily)
        url_daily_allowed, url_daily_count, url_daily_resets = self._check_limit(
            user_id=None,
            resource_type='query',
            resource_key=url_hash,
            window_type='day',
            max_count=settings.url_max_queries_per_day
        )
        
        if not url_daily_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                self.logger.info(f"URL {url_hash} exceeded daily query limit, queueing request")
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Request queued (rate limit: {settings.url_max_queries_per_day} queries/day for this URL)",
                    'resets_in_minutes': url_daily_resets
                }
            
            raise RateLimitExceeded(
                f"Rate limit exceeded: {settings.url_max_queries_per_day} queries per day for this playlist/channel (resets in {url_daily_resets // 60} hours)",
                resets_in_minutes=url_daily_resets,
                limit_type='url_query_daily'
            )
        
        # Check global enumeration limit (hourly)
        global_allowed, global_count, global_resets = self._check_limit(
            user_id=None,
            resource_type='enumeration',
            resource_key='global',
            window_type='hour',
            max_count=settings.global_max_enumerations_per_hour
        )
        
        if not global_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                self.logger.info(f"Global enumeration limit exceeded, queueing request")
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Request queued (global rate limit: {settings.global_max_enumerations_per_hour} enumerations/hour)",
                    'resets_in_minutes': global_resets
                }
            
            raise RateLimitExceeded(
                f"Service busy: Too many active queries. Please try again in {global_resets} minutes.",
                resets_in_minutes=global_resets,
                limit_type='global_enumeration'
            )
        
        # All checks passed
        return {
            'allowed': True,
            'queued': False,
            'user_queries_remaining': settings.user_max_queries_per_hour - user_count,
            'url_queries_remaining': settings.url_max_queries_per_hour - url_count,
            'global_enumerations_remaining': settings.global_max_enumerations_per_hour - global_count,
            'resets_in_minutes': min(user_resets, url_resets, global_resets)
        }
    
    def check_download_limits(
        self,
        user_id: str = "default",
        count: int = 1,
        is_admin: bool = False
    ) -> Dict[str, Any]:
        """
        Check download rate limits before processing videos.
        
        Args:
            user_id: User identifier
            count: Number of videos about to download
            is_admin: Whether user is admin
        
        Returns:
            Dict with status and limit info
        
        Raises:
            RateLimitExceeded: If limit exceeded and not admin
        """
        # Check per-user hourly limit
        user_hourly_allowed, user_hourly_count, user_hourly_resets = self._check_limit(
            user_id=user_id,
            resource_type='download',
            resource_key=None,
            window_type='hour',
            max_count=settings.user_max_downloads_per_hour,
            increment=count
        )
        
        if not user_hourly_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Downloads queued (rate limit: {settings.user_max_downloads_per_hour} downloads/hour)",
                    'resets_in_minutes': user_hourly_resets
                }
            
            raise RateLimitExceeded(
                f"Rate limit exceeded: {settings.user_max_downloads_per_hour} downloads per hour (resets in {user_hourly_resets} minutes)",
                resets_in_minutes=user_hourly_resets,
                limit_type='user_download_hourly'
            )
        
        # Check per-user daily limit
        user_daily_allowed, user_daily_count, user_daily_resets = self._check_limit(
            user_id=user_id,
            resource_type='download',
            resource_key=None,
            window_type='day',
            max_count=settings.user_max_downloads_per_day,
            increment=count
        )
        
        if not user_daily_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Downloads queued (rate limit: {settings.user_max_downloads_per_day} downloads/day)",
                    'resets_in_minutes': user_daily_resets
                }
            
            raise RateLimitExceeded(
                f"Rate limit exceeded: {settings.user_max_downloads_per_day} downloads per day (resets in {user_daily_resets // 60} hours)",
                resets_in_minutes=user_daily_resets,
                limit_type='user_download_daily'
            )
        
        # Check global download limit
        global_allowed, global_count, global_resets = self._check_limit(
            user_id=None,
            resource_type='download',
            resource_key='global',
            window_type='hour',
            max_count=settings.global_max_downloads_per_hour,
            increment=count
        )
        
        if not global_allowed:
            if is_admin and settings.admin_bypass_rate_limits:
                return {
                    'allowed': False,
                    'queued': True,
                    'message': f"Downloads queued (global rate limit: {settings.global_max_downloads_per_hour} downloads/hour)",
                    'resets_in_minutes': global_resets
                }
            
            raise RateLimitExceeded(
                f"Service busy: Too many active downloads. Please try again in {global_resets} minutes.",
                resets_in_minutes=global_resets,
                limit_type='global_download'
            )
        
        return {
            'allowed': True,
            'queued': False,
            'user_downloads_remaining_hourly': settings.user_max_downloads_per_hour - user_hourly_count,
            'user_downloads_remaining_daily': settings.user_max_downloads_per_day - user_daily_count,
            'global_downloads_remaining': settings.global_max_downloads_per_hour - global_count,
            'resets_in_minutes': min(user_hourly_resets, global_resets)
        }
    
    def queue_admin_request(
        self,
        user_id: str,
        request_type: str,
        request_url: str,
        request_params: Optional[Dict[str, Any]] = None,
        priority: int = 0
    ) -> str:
        """
        Queue an admin request that exceeded rate limits.
        
        Returns:
            Queue ID
        """
        import json
        
        queue_item = AdminQueue(
            user_id=user_id,
            request_type=request_type,
            request_url=request_url,
            request_params=json.dumps(request_params) if request_params else None,
            status='pending',
            priority=priority
        )
        
        self.db.add(queue_item)
        self.db.flush()
        
        self.logger.info(f"Queued admin request {queue_item.id}: {request_type} {request_url}")
        
        return queue_item.id
    
    def cleanup_old_records(self, days_old: int = 7):
        """Clean up rate limit records older than N days"""
        cutoff = datetime.utcnow() - timedelta(days=days_old)
        
        deleted = self.db.query(RateLimit).filter(
            RateLimit.window_end < cutoff
        ).delete()
        
        self.db.commit()
        
        self.logger.info(f"Cleaned up {deleted} old rate limit records")
        
        return deleted
