import React from 'react';

// --- Types ---
export interface Role {
  id: string;
  name: string;
  description: string;
  role_type: string;
  is_system_role: boolean;
  company: string;
  company_name: string;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_superuser: boolean;
  roles: Role[];
  // Add anything extra you need from the /me API
}

export interface NavigationItem {
  title: string;
  path: string;
  icon: React.ReactNode;
  icon_size: number;
  children?: NavigationItem[];
}

// --- Menu Config ---
export const ROLE_MENU_CONFIG: Record<
  'superadmin' | 'owner' | 'admin' | 'member',
  string[]
> = {
  superadmin: [
    'Dashboard',
    'Custom Forms',
    'RFID Management',
    'RFID Readers',
    'Reader Types',
    'Asset Scans',
    'Vehicle Management',
    'Transfer Matching Configs',
    'RFID Notifications',
    'Profile',
  ],
  owner: [
    'Dashboard',
    'Assets Listing',
    'Asset Transfer',
    'Asset Disposal',
    'Custom Forms',
    'Bulk Upload',
    'RFID Management',
    'Assets',
    'Asset Images',
    'Locations',
    'Departments',
    'Categories',
    'Sites',
    'Users',
    'Supplier',
    'Manufacturer',
    'Model',
    'Asset Status',
    'Asset Condition',
    'RFID Reader',
    'Vehicle',
    'Barcode Examples',
    'Maintenance',
    'Reports',
    'Floor Plan Management',
    'Floor Plans',
    'Interactive Editor',
    'Master Data',
    'Workflow Management',
    'Audit Management',
    'Audit Requests',
    'Create Audit Request',
    'Pending Audits',
    'Reverifier Audits',
    //'RFID Scanner',
    'RFID Management',
    'RFID Readers',
    'Reader Types',
    'Asset Scans',
    'Vehicle Management',
    'Transfer Matching Configs',
    'RFID Notifications',
    'Schedule Management',
    'Settings',
    'User Management',
    'Profile',
    'User List',
    'Invite User',
    'Role Management',
    'User Groups',
    'Schedules',
    'Create Schedule',
    'Activities',
    'Pending Activities',
    // Master Data children
    'Asset Categories',
    'Asset Status',
    'Asset Conditions',
    'Countries',
    'States',
    'Sites',
    'Locations',
    'Departments',
    'Suppliers',
    'Manufacturers',
    'Models',
    'Activity Types',
    'Cost Templates',
    'Checklist Templates',
    'Depreciation',
  ],
  admin: [
    'Dashboard',
    'Assets Listing',
    'Asset Transfer',
    'Asset Disposal',
    'Custom Forms',
    'Bulk Upload',
    'RFID Management',
    'Assets',
    'Asset Images',
    'Locations',
    'Departments',
    'Categories',
    'Sites',
    'Users',
    'Supplier',
    'Manufacturer',
    'Model',
    'Asset Status',
    'Asset Condition',
    'RFID Reader',
    'Vehicle',
    'Barcode Examples',
    'Maintenance',
    'Reports',
    'Floor Plan Management',
    'Floor Plans',
    'Interactive Editor',
    'Master Data',
    'Workflow Management',
    'Audit Management',
    'Audit Requests',
    'Create Audit Request',
    'Pending Audits',
    'Reverifier Audits',
    //'RFID Scanner',
    'RFID Management',
    'RFID Readers',
    'Reader Types',
    'Asset Scans',
    'Vehicle Management',
    'Transfer Matching Configs',
    'RFID Notifications',
    'Schedule Management',
    'Settings',
    'User Management',
    'Profile',
    'User List',
    'Invite User',
    'Role Management',
    'User Groups',
    'Schedules',
    'Create Schedule',
    'Activities',
    'Pending Activities',
    // Master Data children
    'Asset Categories',
    'Asset Status',
    'Asset Conditions',
    'Countries',
    'States',
    'Sites',
    'Locations',
    'Departments',
    'Suppliers',
    'Manufacturers',
    'Models',
    'Activity Types',
    'Cost Templates',
    'Checklist Templates',
    'Depreciation',
  ],
  member: [
    'Dashboard',
    'Assets Listing',
    'Asset Transfer',
    'Bulk Upload',
    'Assets',
    'Asset Images',
    'Locations',
    'Departments',
    'Categories',
    'Sites',
    'Users',
    'Supplier',
    'Manufacturer',
    'Model',
    'Asset Status',
    'Asset Condition',
    'RFID Reader',
    'Vehicle',
    'Barcode Examples',
    'Maintenance',
    'Reports',
    'Floor Plan Management',
    'Floor Plans',
    'Interactive Editor',
    'Master Data',
    'Workflow Management',
    'Audit Management',
    'Audit Requests',
    'Create Audit Request',
    'Pending Audits',
    'Reverifier Audits',
    //'RFID Scanner',
    'RFID Management',
    'RFID Readers',
    'Reader Types',
    'Asset Scans',
    'Vehicle Management',
    'Transfer Matching Configs',
    'RFID Notifications',
    'Schedule Management',
    'Settings',
    'Help',
    'Profile',
    'Schedules',
    'Create Schedule',
    'Activities',
    'Pending Activities',
    // Master Data children
    'Asset Categories',
    'Asset Status',
    'Asset Conditions',
    'Countries',
    'States',
    'Sites',
    'Locations',
    'Departments',
    'Suppliers',
    'Manufacturers',
    'Models',
    'Activity Types',
    'Role Management',
    'User Groups',
    'Cost Templates',
    'Checklist Templates',
    'Depreciation',
  ],
};

// --- Menu util functions ---

// Determines the primary role for a user (from /me)
function unionMenus(a: string[], b: string[]): string[] {
  return Array.from(new Set([...a, ...b]));
}

export function getAllowedMenuTitles(user?: User): string[] {
  if (!user) return ROLE_MENU_CONFIG.admin;

  const roles = user.roles || [];
  const hasAdmin = roles.some((r) => r.role_type?.toLowerCase() === 'admin');
  const hasOwner = roles.some((r) => r.role_type?.toLowerCase() === 'owner');
  const hasMemberOrUser = roles.some((r) =>
    ['member', 'user'].includes(r.role_type?.toLowerCase() || '')
  );

  let allowedMenus: string[] = [];

  // Start with superadmin menus if the user is a superuser
  if (user.is_superuser) {
    allowedMenus = [...ROLE_MENU_CONFIG.superadmin];
  }

  // Add owner menus if the user has the owner role
  if (hasOwner) {
    allowedMenus = unionMenus(allowedMenus, ROLE_MENU_CONFIG.owner);
  }

  // Add admin menus if the user has the admin role
  if (hasAdmin) {
    allowedMenus = unionMenus(allowedMenus, ROLE_MENU_CONFIG.admin);
  }

  // Add member menus if the user has the member role
  if (hasMemberOrUser) {
    allowedMenus = unionMenus(allowedMenus, ROLE_MENU_CONFIG.member);
  }

  // If no specific roles were found, default to member
  if (allowedMenus.length === 0) {
    allowedMenus = ROLE_MENU_CONFIG.member;
  }

  return allowedMenus;
}

export function getMenuItemsForRole(
  menuItems: NavigationItem[],
  user?: User
): NavigationItem[] {
  const allowedMenus = getAllowedMenuTitles(user);
  return menuItems
    .filter((item) => allowedMenus.includes(item.title))
    .map((item) => {
      if (item.children?.length) {
        const filteredChildren = item.children.filter((child) =>
          allowedMenus.includes(child.title)
        );
        if (filteredChildren.length > 0) {
          return { ...item, children: filteredChildren };
        }
      }
      return { ...item };
    });
}

// Example usage in your SidebarMenu or similar:

/*

import { useGetCurrentUserQuery } from './userApi'; // Your RTK hook
import { menuItems } from './allMenuItems'; // your full menu config

export function SidebarMenu() {
  const { data: user, isLoading } = useGetCurrentUserQuery();
  if (isLoading) return <div>Loading...</div>;
  const filteredMenu = getMenuItemsForRole(menuItems, user);
  return <Sidebar items={filteredMenu} />;
}

*/
