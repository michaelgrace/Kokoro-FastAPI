"use client";

import * as React from "react";

import { toast as baseToast } from "@/hooks/use-toast";

type ToastOptions = {
  id?: string;
  duration?: number;
  description?: React.ReactNode;
  icon?: React.ReactNode;
};

type ToastLoadingOptions = ToastOptions & {
  duration?: number;
};

function buildTitle(message: React.ReactNode, icon?: React.ReactNode) {
  if (!icon) return message;
  return (
    <span className="inline-flex items-center gap-2">
      <span className="shrink-0">{icon}</span>
      <span className="min-w-0">{message}</span>
    </span>
  );
}

function notify(
  variant: "default" | "destructive",
  message: React.ReactNode,
  options?: ToastOptions
) {
  const { id, duration, description, icon } = options ?? {};
  return baseToast({
    id,
    variant,
    title: buildTitle(message, icon),
    description,
    duration,
  });
}

/**
 * A small compatibility layer to replace `react-hot-toast` with our Radix/Shadcn-style toasts.
 *
 * Supports the subset used across Composer today: toast(), toast.success/error/info/loading.
 */
function toast(message: React.ReactNode, options?: ToastOptions) {
  return notify("default", message, options);
}

toast.success = (message: React.ReactNode, options?: ToastOptions) =>
  notify("default", message, options);

toast.info = (message: React.ReactNode, options?: ToastOptions) =>
  notify("default", message, options);

toast.error = (message: React.ReactNode, options?: ToastOptions) =>
  notify("destructive", message, options);

toast.loading = (message: React.ReactNode, options?: ToastLoadingOptions) => {
  const res = notify("default", message, {
    ...options,
    duration: options?.duration ?? 1000000,
  });
  return res.id;
};

export default toast;
