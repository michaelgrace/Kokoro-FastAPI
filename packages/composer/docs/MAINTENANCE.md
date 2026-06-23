# Project Maintenance Instructions

## Documentation Update Protocol

### Implementation Plan Updates

When updating `docs/implementation-plan.md`, follow these strict guidelines:

#### ✅ **DO:**
- **Mark completed tasks** with ✅ and "COMPLETED" status
- **Preserve all historical tasks** - never delete completed items
- **Add completion details** when marking tasks done
- **Use proper status indicators**:
  - ✅ **COMPLETED** - Task finished successfully
  - ⭕ **PENDING** - Not yet started
  - 🔄 **IN PROGRESS** - Currently being worked on
  - ❌ **OBSOLETE** - No longer needed (with reason)

#### ❌ **DON'T:**
- **Never delete completed tasks** - maintain full historical record
- **Don't renumber existing tasks** - maintain chronological order
- **Don't remove context** - keep original descriptions with status updates

#### **Example Updates:**
```markdown
✅ 15. Task Name - **COMPLETED** - [Brief completion note]
⭕ 16. Pending Task Name - Description
🔄 17. In Progress Task - **IN PROGRESS** - [Current status]
❌ 18. Obsolete Task - **OBSOLETE** - Requirements changed to use X instead
```

### **Required Section Updates**

When marking major features complete, also update these sections:

1. **Technology Choices** - If tech stack decisions changed
2. **API Endpoints** - For new API routes added
3. **Configuration** - For new environment variables
4. **Dependencies** - For new packages added
5. **Data Model** - For schema changes

### **Status Tracking**

The implementation plan serves as both:
- **Historical record** of what was built and when
- **Current status** of remaining work
- **Decision log** for technical choices made

### **Cross-References**

When updating task status, check and update:
- Related tasks that may be affected
- Dependencies between tasks
- Timeline estimates for remaining work

## Code Maintenance

### **Commit Messages**
Use conventional commit format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation updates
- `refactor:` for code improvements
- `test:` for test additions

### **Branch Strategy**
- `master` - stable, deployable code
- Feature branches for new development
- PR review required for master merges

---

**Remember**: The implementation plan is a living document that should reflect the complete journey of the project, not just current state.