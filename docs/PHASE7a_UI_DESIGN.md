# Phase 7a: Task Management UI Design - User Experience & Visual Interface

## 1. Overview

This document outlines the UI/UX design for Phase 7a of the Opti task management system. The design focuses on creating a calm, usable productivity tool that feels like a polished product rather than an admin panel. The interface emphasizes simplicity, clear visual hierarchy, and intuitive workflows.

**Design Philosophy:**
- Clean, uncluttered interface with ample white space
- Calm, professional color palette optimized for extended use
- Clear visual hierarchy that highlights important information
- Intuitive workflows that reduce cognitive load
- Consistent interaction patterns throughout the application

---

## 2. Visual Design System

### 2.1 Color Palette

**Primary Colors:**
- Primary Blue: `#3B82F6` (buttons, active states, links)
- Primary Dark: `#1E40AF` (hover states, deep actions)
- Primary Light: `#DBEAFE` (subtle backgrounds)

**Status Colors:**
- Success Green: `#10B981` (completed, success states)
- Warning Yellow: `#FBBF24` (due soon, caution)
- Error Red: `#EF4444` (errors, overdue, cancelled)
- Info Gray: `#6B7280` (inactive, secondary text)
- Neutral White: `#FFFFFF` (backgrounds, cards)
- Neutral Light: `#F9FAFB` (subtle backgrounds)

**Priority Colors:**
- Urgent: `#EF4444` (red)
- High: `#F97316` (orange)
- Medium: `#EAB308` (yellow)
- Low: `#8B5CF6` (purple)

### 2.2 Typography

**Font Stack:**
- Primary: Inter, system-ui, sans-serif
- Monospace: JetBrains Mono, SFMono-Regular, Consolas, monospace

**Typography Scale:**
- H1: 2.25rem (36px), font-weight: 600 (Dashboard titles)
- H2: 1.875rem (30px), font-weight: 600 (Section headers)
- H3: 1.5rem (24px), font-weight: 600 (Modal titles, Card headers)
- H4: 1.25rem (20px), font-weight: 500 (Subsection headers)
- Body Large: 1rem (16px), font-weight: 400 (Main content)
- Body Regular: 0.875rem (14px), font-weight: 400 (Regular text)
- Body Small: 0.75rem (12px), font-weight: 400 (Labels, meta info)

### 2.3 Spacing & Layout

**Spacing Scale (based on 4px base unit):**
- 4px: Micro spacing (between icon and text)
- 8px: Tight spacing (form elements, small gaps)
- 12px: Comfortable spacing (card padding, element separation)
- 16px: Standard spacing (section margins, group separation)
- 24px: Generous spacing (major section breaks)
- 32px: Wide spacing (dashboard grid gutters)

**Layout Grid:**
- Container max-width: 1400px
- Main content area: 1200px max-width
- Sidebar width: 280px
- Card padding: 16px
- Form element height: 40px

### 2.4 Component Sizing

**Buttons:**
- Small: 28px height, 8px horizontal padding
- Medium: 36px height, 12px horizontal padding (default)
- Large: 44px height, 16px horizontal padding (primary actions)

**Inputs:**
- Height: 40px
- Border radius: 6px
- Border: 1px solid #E5E7EB
- Focus: 2px solid #3B82F6

**Cards:**
- Border radius: 8px
- Box shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1)
- Hover shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)

---

## 3. Core View Designs

### 3.1 Task Dashboard

**Layout Structure:**
```
┌─────────────────────────────────────────────────────────┐
│ Header: Task Dashboard | New Task Button               │
├─────────────────────────────────────────────────────────┤
│ Filters: [Status ▼] [Priority ▼] [Due Date ▼] [Search]  │
├─────────────────────────────────────────────────────────┤
│ View Toggle: [Kanban] [List] | Show Completed [ ]      │
├─────────────────────────────────────────────────────────┤
│ Main Content Area                                       │
│ ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐               │
│ │Pending│ │In Prog│ │Complet│ │Cancel │               │
│ │   3   │ │   2   │ │   1   │ │   0   │               │
│ │       │ │       │ │       │ │       │               │
│ │ [Task │ │ [Task │ │ [Task │ │       │               │
│ │ Card] │ │ Card] │ │ Card] │ │       │               │
│ └───────┘ └───────┘ └───────┘ └───────┘               │
└─────────────────────────────────────────────────────────┘
```

**Visual Elements:**

**Header Section:**
- Title: "Task Dashboard" in H2 typography
- Primary "New Task" button with plus icon on right side
- Subtle divider line separating header from filters

**Filter Bar:**
- Horizontal row of filter chips with dropdowns
- Search input with magnifying glass icon
- All elements aligned to a consistent 40px height
- Subtle hover states on interactive elements

**View Controls:**
- Toggle buttons for Kanban/List views with icons
- "Show completed" checkbox with accompanying text
- All controls grouped with consistent spacing

**Column Headers (Kanban View):**
- Bold section titles in H4 typography
- Task count in parentheses
- Subtle background color for visual grouping
- Drop target visual indicator when dragging

**Task Cards (Kanban View):**
- White background with subtle shadow
- Rounded corners (8px)
- Priority indicator as colored dot on left side
- Title in body large typography
- Due date badge if applicable
- Compact footer with status and actions
- Smooth drag-and-drop animation
- Hover state darkens background slightly

**Task Rows (List View):**
- Clean table-style layout
- Alternating row colors for readability
- Sortable column headers with arrows
- Action buttons in rightmost column
- Hover state highlights entire row

### 3.2 Inbox Management

**Quick Capture Bar:**
```
┌─────────────────────────────────────────────────────────┐
│ [Capture Icon] [Input: "What do you need to do?"]      │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**Visual Elements:**
- Fixed position at bottom of screen or top of main content
- Subtle background color (#F9FAFB)
- Input field with placeholder text
- Capture icon (pencil or plus) on left
- Input expands to fill available space
- Subtle border and rounded corners
- On focus: border turns blue, background becomes white

**Inbox Feed Layout:**
```
┌─────────────────────────────────────────────────────────┐
│ Inbox Items (3)                                         │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ [Status] Original text: "Call John about meeting"   │ │
│ │        [Expand ▼]                                   │ │
│ │        [Accept] [Edit] [Discard]                    │ │
│ └─────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ [Status] Original text: "Buy groceries tomorrow"    │ │
│ │        [Expand ▼]                                   │ │
│ │        [Accept] [Edit] [Discard]                    │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

**Status Indicators:**
- Captured: Gray circle with dash icon
- Enriching: Blue circle with spinner animation
- Enriched: Green circle with checkmark
- Failed: Red circle with exclamation
- Materialized: Hidden by default (archived)

**Item Cards:**
- Clean card design with subtle shadow
- Status indicator with descriptive text
- Original text displayed prominently
- Expandable section showing enriched details
- Action buttons with clear affordances
- Smooth animations for expand/collapse

### 3.3 Task Detail Modal

**Modal Structure:**
```
┌─────────────────────────────────────────────────────────┐
│ [X] Task Details                     [Save] [Complete]  │
├─────────────────────────────────────────────────────────┤
│ Title: [_____________________________]                  │
│                                                         │
│ Description:                                            │
│ [___________________________________________________]  │
│ [___________________________________________________]  │
│ [___________________________________________________]  │
│                                                         │
│ Status: [Pending ▼] Priority: [Medium ▼]               │
│ Due Date: [2024-01-15 ▼]                              │
│                                                         │
│ Created: 2024-01-10 | Updated: 2024-01-12              │
│ Source: Inbox Item #abc123                             │
└─────────────────────────────────────────────────────────┘
```

**Visual Elements:**
- Centered modal with semi-transparent overlay
- Clean header with title and action buttons
- Consistent form field styling
- Clear visual hierarchy with appropriate spacing
- Subtle borders and shadows for depth
- Action buttons positioned consistently
- Read-only metadata in smaller, lighter text

**Field Styling:**
- Input fields: 40px height, rounded corners, subtle border
- Textarea: Multi-line with appropriate height
- Dropdowns: Consistent with input styling
- Date picker: Integrated with input field
- Labels: Clear and positioned above fields
- Validation: Error states with red border and helper text

---

## 4. Interaction Patterns

### 4.1 Drag-and-Drop (Kanban Board)
- **Drag Start:** Card lifts with increased shadow and scale
- **Hover Target:** Column highlights with subtle color change
- **Drop Animation:** Smooth transition to new position
- **Visual Feedback:** Ghost element shows drop position
- **Failure State:** Card bounces back to original position

### 4.2 Form Interactions
- **Input Focus:** Border turns blue, slight glow effect
- **Button Hover:** Background darkens, cursor changes to pointer
- **Loading States:** Spinner icon with disabled state
- **Success States:** Green checkmark with brief success message
- **Error States:** Red border with error message below field

### 4.3 Navigation Patterns
- **Breadcrumb Trail:** Clear path indication for nested views
- **Tab Navigation:** Underlined active state, subtle hover states
- **Modal Overlay:** Semi-transparent background, centered content
- **Dropdown Menus:** Smooth open/close animations
- **Tooltips:** Subtle appearance on hover with 500ms delay

### 4.4 Loading & Feedback
- **Skeleton Screens:** Gray placeholders during loading
- **Progress Indicators:** Subtle progress bars for longer operations
- **Toast Notifications:** Brief, dismissible messages in corner
- **Inline Validation:** Real-time feedback during form entry
- **Empty States:** Friendly illustrations with clear next steps

---

## 5. User Flows

### 5.1 Capture → Enrich → Materialize Flow
1. **Capture:** User types in Quick Capture Bar and presses Enter
   - Visual: Input field clears with success animation
   - Feedback: Toast notification "Captured! AI analyzing..."
2. **Enrichment:** Background processing occurs
   - Visual: Inbox item shows "Enriching" status with spinner
   - Feedback: Periodic polling updates status
3. **Review:** Enriched draft appears in Inbox Feed
   - Visual: Status changes to "Ready to review" with green indicator
   - Feedback: Notification if user is on different page
4. **Materialize:** User accepts draft to create task
   - Visual: MaterializeModal opens with draft details
   - Interaction: User can edit before accepting
   - Result: Task appears in Task Dashboard

### 5.2 Kanban Workflow
1. **View Task:** User sees task in current status column
   - Visual: Task card displays title, priority, due date
2. **Change Status:** User drags task to different column
   - Interaction: Card lifts, target column highlights
   - Visual: Optimistic update, API call follows
   - Feedback: Success/error notification if API fails
3. **Complete Task:** Move to "Completed" column
   - Visual: Card fades out after successful update
   - Feedback: Confirmation toast appears

### 5.3 Task Editing Flow
1. **Open Modal:** User clicks task or "Edit" button
   - Animation: Modal slides in smoothly
2. **Make Changes:** User modifies task details
   - Interaction: Real-time validation
   - Visual: Changed fields highlighted
3. **Save:** User clicks "Save" button
   - Visual: Button shows loading state
   - Feedback: Success toast on completion
   - Result: Modal closes, dashboard updates

---

## 6. Responsive Considerations

### 6.1 Desktop (1200px+)
- Full 4-column Kanban view
- Detailed Task Dashboard with all controls
- Side-by-side Inbox and Task views possible

### 6.2 Tablet (768px-1199px)
- 2-column Kanban view
- Stacked layout for dashboard controls
- Collapsible sidebar navigation
- Touch-friendly button sizes

### 6.3 Mobile Adjustments (Future - Phase 7b)
- List view as default (simpler on small screens)
- Bottom navigation
- Swipe gestures for common actions
- Simplified filter controls

---

## 7. Accessibility Guidelines

### 7.1 Color & Contrast
- Minimum 4.5:1 contrast ratio for normal text
- Minimum 3:1 contrast ratio for large text
- Color not used as sole indicator of status
- High contrast mode support

### 7.2 Keyboard Navigation
- Tab order follows visual hierarchy
- Focus indicators on all interactive elements
- Keyboard shortcuts for common actions
- Skip links for main content areas

### 7.3 Screen Reader Support
- Proper heading hierarchy (H1 → H4)
- ARIA labels for status indicators
- Descriptive alt text for icons
- Live regions for dynamic content updates

### 7.4 Motor Impairments
- Adequate touch target sizes (44px minimum)
- Adjustable timing for animations
- Single-action alternatives for complex gestures
- Clear visual feedback for all interactions

---

## 8. Animation Principles

### 8.1 Duration Guidelines
- Micro-interactions: 100-200ms
- Component transitions: 200-300ms
- Page transitions: 300-500ms
- Loading states: Continuous until completion

### 8.2 Easing Curves
- Default: `cubic-bezier(0.4, 0, 0.2, 1)` (Material Design standard)
- Emphasized: `cubic-bezier(0.2, 0.8, 0.2, 1)`
- Decelerated: `cubic-bezier(0, 0, 0.2, 1)`
- Accelerated: `cubic-bezier(0.4, 0, 1, 1)`

### 8.3 Animation Types
- **Entrance:** Slide up from bottom or fade in
- **Exit:** Fade out or slide down
- **State Changes:** Color and size transitions
- **Feedback:** Subtle bounces or pulses for user actions
- **Loading:** Smooth, predictable animations

---

## 9. Component Specifications

### 9.1 Task Card Component
```
┌─────────────────────────────────┐
│ [Priority Dot] Title           │
│                                │
│ [Due Date Badge] [Status Badge]│
│                                │
│ [Action Buttons]               │
└─────────────────────────────────┘
```

**Props:**
- `task`: Task object with all properties
- `onStatusChange`: Callback for drag-and-drop
- `onClick`: Callback for card click (open detail)
- `showActions`: Boolean to show/hide action buttons

**States:**
- Default: Normal appearance
- Hover: Slight shadow increase
- Dragging: Lifted with increased shadow
- Selected: Border highlight

### 9.2 Status Badge Component
```
[Pending] [In Progress] [Completed] [Cancelled]
```

**Visual:**
- Rounded rectangle (20px height)
- Appropriate color for status
- Consistent typography
- Subtle shadow for depth

**Colors:**
- Pending: Gray background (#6B7280)
- In Progress: Blue background (#3B82F6)
- Completed: Green background (#10B981)
- Cancelled: Red background (#EF4444)

### 9.3 Priority Indicator
```
[●] [●] [●] [●]
Low High Urgent
```

**Visual:**
- Colored dot with appropriate hue
- Size: 8px diameter
- Consistent placement
- Tooltip with priority name on hover

---

## 10. Error & Empty States

### 10.1 Error States
- **Form Errors:** Red border, error message below field
- **API Errors:** Toast notification with retry option
- **Network Errors:** Clear message with reload button
- **Validation Errors:** Inline messages with field highlighting

### 10.2 Empty States
- **No Tasks:** Friendly illustration with "Add your first task" CTA
- **No Inbox Items:** Simple message "All caught up!" with capture CTA
- **No Search Results:** "No tasks match your search" with suggestion to modify filters
- **Loading States:** Skeleton components maintaining layout

---

## 11. Quality Assurance Checklist

### 11.1 Visual Consistency
- [ ] All buttons use consistent sizing and styling
- [ ] Typography hierarchy is maintained throughout
- [ ] Color usage follows established palette
- [ ] Spacing is consistent between components
- [ ] Shadows and borders are uniform

### 11.2 Interaction Quality
- [ ] Hover states are consistent and meaningful
- [ ] Loading states are properly implemented
- [ ] Error states are clear and actionable
- [ ] Animations are smooth and purposeful
- [ ] Focus states are visible and logical

### 11.3 Accessibility
- [ ] All interactive elements are keyboard accessible
- [ ] Color contrast meets WCAG standards
- [ ] ARIA attributes are properly implemented
- [ ] Screen reader experience is tested
- [ ] Alternative navigation methods exist

### 11.4 Performance
- [ ] UI responds quickly to user input
- [ ] Animations maintain 60fps
- [ ] Loading states are implemented appropriately
- [ ] Network requests are optimized
- [ ] Memory usage is reasonable

---

## 12. Implementation Notes

### 12.1 Component Library Approach
- Build reusable components for consistent styling
- Use CSS variables for theme consistency
- Implement design tokens for spacing, colors, typography
- Create component documentation for developers

### 12.2 Theme Flexibility
- Support light/dark mode if needed in future
- Use CSS custom properties for easy theme switching
- Consider user preferences for reduced motion
- Allow for brand customization if needed

### 12.3 Future Scalability
- Design components to accommodate additional features
- Maintain consistent patterns for new views
- Plan for mobile responsiveness in initial design
- Consider internationalization requirements

This UI/UX design provides a comprehensive framework for implementing the Opti task management interface as a polished, professional productivity tool that prioritizes user experience and visual clarity.