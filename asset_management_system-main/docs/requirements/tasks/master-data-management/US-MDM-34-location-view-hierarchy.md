# Task ID: US-MDM-34-location-hierarchy-tree-dropdown

## Title
Show Tree View of Location Hierarchy on Site Selection

## Description
Improve the Location Hierarchy screen by populating the "Site" dropdown with data from the backend and, upon site selection, dynamically rendering a tree view representing that site's location hierarchy. The hierarchy should intuitively show nested levels such as: `Test > Test1 > Test2`.

## Objective for the Agent
Enhance the existing UI to show a location hierarchy tree for the selected site using current styling patterns. Fetch sites from API and use the `LocationDetail.tsx` structure as a design reference for displaying hierarchy.

## Acceptance Criteria
- [ ] Populate "Site" dropdown using GET API: `http://localhost:3000/api/v1/assets/sites/`
- [ ] On selecting a site, fetch and display its location hierarchy
- [ ] Hierarchy must be visualized as a tree (multi-level support, intuitive design)
- [ ] The UI must align with the styling and layout patterns from `LocationDetail.tsx` (`Hierarchy Path:` block)
- [ ] Show default text: "Please select a site to view its location hierarchy"
- [ ] Respect "Include Inactive" toggle when displaying sites
- [ ] Ensure screen is responsive and accessible

## Input Data / Constraints
- API: `GET /api/v1/assets/sites/` — returns site list
- Use design/UX inspiration from:  
  `frontend/src/components/locations/LocationDetail/LocationDetail.tsx`
- Hierarchy structure may be nested: `xxx > xxx > xxx > xxxx`
- Tree view must handle multiple children under any node
- Use only standard component libraries already used in the project

## Suggested Output
- [ ] Updated React component for `LocationHierarchy` screen
- [ ] Tree rendering logic for hierarchy view
- [ ] Refactor/extend `LocationDetail.tsx` if reusable
- [ ] Optional CSS module if required for styling
- [ ] Unit tests for:
  - Site list loading
  - Tree rendering
  - Fallback state handling

## Developer Notes (Optional)
- Consider using a collapsible tree structure for clarity
- Avoid overloading dropdown — use async search if needed
- Ensure that hierarchy rendering is optimized for deep nesting

