import { User } from '@/store/api/userApi';
import {
  AddCircle as AddIcon,
  CheckCircle as ApprovalIcon,
  CheckCircle,
  Assessment as AssessmentIcon,
  Assignment as AssignmentIcon,
  Business as BusinessIcon,
  Category as CategoryIcon,
  ChevronLeft as ChevronLeftIcon,
  ChevronRight as ChevronRightIcon,
  Dashboard as DashboardIcon,
  DeleteOutline as DeleteOutlineIcon,
  Description as DescriptionIcon,
  DirectionsCar,
  Edit as EditIcon,
  Group as GroupIcon,
  ListAlt as ListAltIcon,
  LocationCity as LocationCityIcon,
  Map as MapIcon,
  Notifications as NotificationsIcon,
  PersonAdd as PersonAddIcon,
  Person as PersonIcon,
  Place as PlaceIcon,
  QrCodeScanner as QrCodeScannerIcon,
  Schedule as ScheduleIcon,
  Settings as SettingsIcon,
  Storefront as StorefrontIcon,
  SwapHoriz as SwapHorizIcon,
  BarChart as BarChartIcon,
  Sensors as SensorsIcon,
  BarChart as ChartIcon,
  Image as ImageIcon,
  Map as FloorPlanIcon,
  DynamicForm as DynamicFormIcon,
  Widgets as WidgetsIcon,
  Build as BuildIcon,
  PrecisionManufacturing as ManufactureIcon,
  ModelTraining as Model,
} from '@mui/icons-material';
import FactCheckIcon from '@mui/icons-material/Assessment';
import {
  Box,
  ClickAwayListener,
  Drawer,
  Fade,
  IconButton,
  Paper,
  Popper,
  Tooltip,
  Typography,
  useTheme,
} from '@mui/material';
import React, { useEffect, useRef, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import Images from '../../../assets/Images';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
import {
  getMenuItemsForRole,
  NavigationItem,
} from '../../../utils/menuRoleUtils';
import {
  getPermissionBasedMenuItems,
} from '../../../utils/permissionMenuUtils';
import usePermissions from '@/hooks/usePermissions';
import styles from './sidebar.module.scss';
// Extend the User interface to include is_superuser property
interface ExtendedUser extends User {
  is_superuser?: boolean;
}
import {
  useGetAuth0MeQuery,
} from '@/store/api/userApi';
import { getDocumentUrl } from '@/services/documentService';

interface SidebarProps {
  drawerWidth: number;
  open: boolean;
  onClose: () => void;
  variant: 'permanent' | 'persistent' | 'temporary';
  collapsed?: boolean;
  onToggleCollapse?: () => void;
}

  // Menu navigation array - Updated to use Material-UI icons consistently
  const menuNavigation: NavigationItem[] = [
    {
      title: 'Dashboard',
      path: '/dashboard',
      icon: <DashboardIcon />,
      icon_size: 14,
    },
    {
      title: 'User Management',
      path: '/users',
      icon: <GroupIcon />,
      icon_size: 14,
      children: [
        {
          title: 'User List',
          path: '/users',
          icon: <GroupIcon />,
          icon_size: 14,
        },
        {
          title: 'Invite User',
          path: '/users/invite',
          icon: <PersonAddIcon />,
          icon_size: 14,
        },
        {
          title: 'Role Management',
          path: '/role-management',
          icon: <GroupIcon />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'Assets Listing',
      path: '/assets',
      icon: <ListAltIcon />,
      icon_size: 14,
    },
    {
      title: 'Asset Transfer',
      path: '/asset-transfer',
      icon: <SwapHorizIcon />,
      icon_size: 14,
    },
    {
      title: 'Asset Disposal',
      path: '/asset-disposal',
      icon: <DeleteOutlineIcon />,
      icon_size: 14,
    },
     {
      title: 'Asset Tag Template',
      path: '/asset-tag-template',
      icon: <DeleteOutlineIcon />,
      icon_size: 14,
    },
   
    {
      title: 'Floor Plan Management',
      path: '/floor-plans',
      icon: <FloorPlanIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Floor Plans',
          path: '/floor-plans',
          icon: <FloorPlanIcon />,
          icon_size: 14,
        },
        {
          title: 'Interactive Editor',
          path: '/interactive-editor',
          icon: <EditIcon />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'Depreciation',
      path: '/depreciation',
      icon: <AssessmentIcon />,
      icon_size: 14,
    },
    {
      title: 'Reports',
      path: '/reports',
      icon: <BarChartIcon />,
      icon_size: 14,
      children: [
        {
          title: 'All Reports',
          path: '/reports',
          icon: <BarChartIcon />,
          icon_size: 14,
        },
        // {
        //   title: 'Asset Transfer Reports',
        //   path: '/reports/asset-transfers',
        //   icon: <SwapHorizIcon />,
        //   icon_size: 14,
        // },
      ],
    },
    {
      title: 'Audit Management',
      path: '/audit/requests',
      icon: <AssessmentIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Audit Requests',
          path: '/audit/requests',
          icon: <AssessmentIcon />,
          icon_size: 14,
        },
        // {
        //   title: 'Create Audit Request',
        //   path: '/audit/requests/create',
        //   icon: <AddIcon />,
        //   icon_size: 14,
        // },
        {
          title: 'Pending Audits',
          path: '/audit/pending',
          icon: <AssignmentIcon />,
          icon_size: 14,
        },
        {
          title: 'Reverifier Audits',
          path: '/audit/reverifier',
          icon: <CheckCircle />,
          icon_size: 14,
        },
        {
          title: 'RFID Scanner',
          path: '/audit/rfid-scanner',
          icon: <QrCodeScannerIcon />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'RFID Management',
      path: '/rfid/readers',
      icon: <SensorsIcon />,
      icon_size: 14,
      children: [
        {
          title: 'RFID Readers',
          path: '/rfid/readers',
          icon: <SensorsIcon />,
          icon_size: 14,
        },
        {
          title: 'Vehicle Management',
          path: '/rfid/vehicles',
          icon: <DirectionsCar />,
          icon_size: 14,
        },
        // {
        //   title: 'Transfer Matching Configs',
        //   path: '/rfid/transfer-matching-configs',
        //   icon: <SettingsIcon />,
        //   icon_size: 14,
        // },        
      ],
    },
    {
      title: 'Schedule Management',
      path: '/schedule-management',
      icon: <ScheduleIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Schedules',
          path: '/schedule-management/schedules',
          icon: <ScheduleIcon />,
          icon_size: 14,
        },
        
        // {
        //   title: 'Create Schedule',
        //   path: '/schedule-management/schedules/create',
        //   icon: <AddIcon />,
        //   icon_size: 14,
        // },
        {
          title: 'Activities',
          path: '/schedule-management/activities',
          icon: <AssignmentIcon />,
          icon_size: 14,
        },
        {
          title: 'User Groups',
          path: '/user-groups',
          icon: <GroupIcon />,
          icon_size: 14,
        },
         {
          title: 'Activity Types',
          path: '/activity-types',
          icon: <ListAltIcon />,
          icon_size: 14,
        },
        {
          title: 'Checklist Templates',
          path: '/checklist-templates',
          icon: <ListAltIcon />,
          icon_size: 14,
        },
       
        {
          title: 'Cost Templates',
          path: '/cost-templates',
          icon: <DescriptionIcon />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'Master Data',
      path: '/master-data',
      icon: <SettingsIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Sites',
          path: '/sites',
          icon: <LocationCityIcon />,
          icon_size: 14,
        },
        {
          title: 'Locations',
          path: '/locations',
          icon: <PlaceIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Categories',
          path: '/asset-categories',
          icon: <CategoryIcon />,
          icon_size: 14,
        },
        {
          title: 'Departments',
          path: '/departments',
          icon: <BusinessIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Status',
          path: '/asset-statuses',
          icon: <ListAltIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Conditions',
          path: '/asset-conditions',
          icon: <FactCheckIcon />,
          icon_size: 14,
        },
        {
          title: 'Manufacturers',
          path: '/manufacturers',
          icon: <ManufactureIcon />,
          icon_size: 14,
        },
        {
          title: 'Models',
          path: '/models',
          icon: <Model />,
          icon_size: 14,
        },
        {
          title: 'Suppliers',
          path: '/suppliers',
          icon: <StorefrontIcon />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'Custom Forms Management',
      path: '/custom-forms',
      icon: <DynamicFormIcon />,
      icon_size: 14,
      children: [
      {
        title: 'Custom Forms',
        path: '/custom-forms/entity-forms',
        icon: <DynamicFormIcon />,
        icon_size: 14,
      },
      {
        title: 'List Masters',
        path: '/custom-forms/list-masters',
        icon: <ListAltIcon />,
        icon_size: 14,
      },
    ]},
    {
      title: 'Workflow Management',
      path: '/workflow-management',
      icon: <AssignmentIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Workflow Templates',
          path: '/workflow-templates',
          icon: <AssignmentIcon />,
          icon_size: 14,
        },
        {
          title: 'Approval Tasks',
          path: '/approval-tasks',
          icon: <ApprovalIcon />,
          icon_size: 14,
        },
        {
          title: 'Workflow Transactions',
          path: '/approval-tasks/workflow-transactions',
          icon: <AssignmentIcon />,
          icon_size: 14,
        },
        // {
        //   title: 'Workflow Analytics',
        //   path: '/approval-tasks/workflow-transactions/workflow-analytics',
        //   icon: <AssessmentIcon />,
        //   icon_size: 14,
        // },
        // {
        //   title: 'Audit Trail',
        //   path: '/workflow-audit-trail',
        //   icon: <AssessmentIcon />,
        //   icon_size: 14,
        // },
      ],
    },
     {
      title: 'Bulk Upload',
      path: '/bulk-upload',
      icon: <ListAltIcon />,
      icon_size: 14,
      children: [
        {
          title: 'Sites',
          path: '/bulk-upload/sites',
          icon: <LocationCityIcon />,
          icon_size: 14,
        },
        {
          title: 'Locations',
          path: '/bulk-upload/locations',
          icon: <PlaceIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Categories',
          path: '/bulk-upload/categories',
          icon: <CategoryIcon />,
          icon_size: 14,
        },
        {
          title: 'Departments',
          path: '/bulk-upload/departments',
          icon: <BusinessIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Status',
          path: '/bulk-upload/asset_status',
          icon: <ListAltIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Condition',
          path: '/bulk-upload/asset_condition',
          icon: <FactCheckIcon />,
          icon_size: 14,
        },
        {
          title: 'Manufacturer',
          path: '/bulk-upload/manufacturer',
          icon: <ManufactureIcon />,
          icon_size: 14,
        },
        {
          title: 'Model',
          path: '/bulk-upload/model',
          icon: <Model />,
          icon_size: 14,
        },
        {
          title: 'Supplier',
          path: '/bulk-upload/supplier',
          icon: <StorefrontIcon />,
          icon_size: 14,
        },
        {
          title: 'Users',
          path: '/bulk-upload/users',
          icon: <GroupIcon />,
          icon_size: 14,
        },
        {
          title: 'Assets',
          path: '/bulk-upload/assets',
          icon: <ListAltIcon />,
          icon_size: 14,
        },
        {
          title: 'Asset Images',
          path: '/bulk-upload/asset_images',
          icon: <ImageIcon />,
          icon_size: 14,
        },
        {
          title: 'RFID Reader',
          path: '/bulk-upload/reader',
          icon: <SensorsIcon />,
          icon_size: 14,
        },
        {
          title: 'Vehicle',
          path: '/bulk-upload/vehicle',
          icon: <DirectionsCar />,
          icon_size: 14,
        },
      ],
    },
    {
      title: 'Profile',
      path: '/profile',
      icon: <PersonIcon />,
      icon_size: 14,
    },
  ];

// ---------------------------
// --- Sidebar Component ---
// ---------------------------
interface SidebarProps {
  drawerWidth: number;
  open: boolean;
  onClose: () => void;
  variant: 'permanent' | 'persistent' | 'temporary';
  collapsed?: boolean;
  onToggleCollapse?: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({
  drawerWidth,
  open,
  onClose,
  variant,
  collapsed = false,
  onToggleCollapse,
}) => {
  const theme = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const { data: currentUser, isLoading: userLoading } = useGetCurrentUserQuery();
  const { data: auth0MeData, isLoading: auth0Loading } = useGetAuth0MeQuery();
  const { canAdd } = usePermissions();

  const [activeMainMenu, setActiveMainMenu] = useState('Dashboard');
  const [expandedMenus, setExpandedMenus] = useState<string[]>([]);
  const [filteredMenu, setFilteredMenu] = useState<NavigationItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [hoveredItem, setHoveredItem] = useState<string | null>(null);
  const hoverTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  // Flyout submenu shown next to a parent item while the sidebar is collapsed
  // `flyout` keeps the last item/anchor so the panel keeps its content and
  // position during the fade-out; visibility is driven by `flyoutOpen`.
  const [flyout, setFlyout] = useState<{ item: NavigationItem; anchorEl: HTMLElement } | null>(null);
  const [flyoutOpen, setFlyoutOpen] = useState(false);
  const flyoutCloseTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  // True once the flyout was explicitly clicked open; a second click closes it
  const flyoutPinnedRef = useRef(false);

  const collapsedWidth = 64;
  const currentWidth = collapsed ? collapsedWidth : drawerWidth;

  // 1) Fetch logo URL from API and memoize it; null if not available or blank
  const [apiLogo, setApiLogo] = useState<string | null>(null);

  // ── Brand colors ──────────────────────────────────────────────────────
  // FIX (root cause of inconsistent colors): the previous "inactive" icon
  // color was `theme.palette.primary.main`, which is literally the same
  // value as ACTIVE_COLOR below. That made every icon render green all the
  // time — active, hovered, or at rest — so there was never a real default
  // state to return to. We now define explicit, distinct rest-state colors
  // that match the reference scss (`rgba(0, 0, 0, 0.87)` for parent text,
  // `rgba(0, 0, 0, 0.7)` for parent icons / child text, `rgba(0,0,0,0.6)`
  // for child icons).
  const ACTIVE_COLOR = theme.palette.primary.main;
  const ACTIVE_BG = 'rgba(63, 174, 42, 0.1)';
  const DEFAULT_TEXT_COLOR = 'rgba(0, 0, 0, 0.87)';
  const DEFAULT_ICON_COLOR = 'rgba(0, 0, 0, 0.7)';
  const DEFAULT_CHILD_TEXT_COLOR = 'rgba(0, 0, 0, 0.7)';

  useEffect(() => {
    let cancelled = false;

    const fetchLogo = async () => {
      const logoId =
        auth0MeData?.user?.company_details?.profile?.logo ??
        auth0MeData?.user?.company_details?.profile?.logo_url;

      if (!logoId) {
        if (!cancelled) setApiLogo(null);
        return;
      }

      try {
        const url = await getDocumentUrl(logoId);
        if (!cancelled) {
          setApiLogo(url || null);
        }
      } catch (err) {
        console.error('Logo fetch failed:', err);
        if (!cancelled) setApiLogo(null);
      }
    };

    fetchLogo();

    return () => {
      cancelled = true;
    };
  }, [auth0MeData]);

  // 2) Final image source; null means "not decided", so render placeholder only
  const [logoSrc, setLogoSrc] = useState<string | null>(null);

  // 3) Preload utility
  const preload = (src: string) =>
    new Promise<boolean>((resolve) => {
      const img = new Image();
      img.onload = () => resolve(true);
      img.onerror = () => resolve(false);
      img.src = src;
    });

  // 4) Decide final logo strictly after preload; never render fallback before this
  useEffect(() => {
    let canceled = false;
    
    // Skip if still loading basic user info
    if (auth0Loading) return;

    const decideLogo = async () => {
      // If we have an API logo URL, preload it
      if (apiLogo) {
        const ok = await preload(apiLogo);
        if (!canceled) {
          setLogoSrc(ok ? apiLogo : Images.LOGO);
        }
      } else {
        // Check if there's a logo ID in the data that we're still waiting to fetch
        const logoId =
          auth0MeData?.user?.company_details?.profile?.logo ??
          auth0MeData?.user?.company_details?.profile?.logo_url;

        // If there's a logo ID but apiLogo is still null, wait for the fetch to complete
        if (logoId && !apiLogo) {
          return;
        }

        // If no logo ID exists at all, or fetching already resulted in null
        if (!canceled) {
          setLogoSrc(Images.LOGO);
        }
      }
    };

    decideLogo();
    
    return () => {
      canceled = true;
    };
  }, [apiLogo, auth0Loading, auth0MeData]);

  useEffect(() => {
    return () => {
      if (apiLogo) {
        URL.revokeObjectURL(apiLogo);
      }
    };
  }, [apiLogo]);

  // --------- Filter menu items based on user permissions ----------
  useEffect(() => {
    if (!userLoading) {
      setIsLoading(true);
      if (auth0MeData?.user) {
        const allowedActions = auth0MeData.user.allowed_ui_actions || [];
        
        // Use permission-based filtering if allowed_ui_actions is available
        if (allowedActions.length > 0) {
          const filtered = getPermissionBasedMenuItems(menuNavigation, allowedActions);
          setFilteredMenu(filtered);
        } else {
          // Fallback to role-based filtering if no allowed_ui_actions
          const userWithSuperuser = {
            ...currentUser,
            is_superuser: (currentUser as ExtendedUser).is_superuser ?? false,
            roles: currentUser?.roles || [],
          };
          const filtered = getMenuItemsForRole(menuNavigation, userWithSuperuser as any);
          setFilteredMenu(filtered);
        }
      } else if (currentUser) {
        // Fallback to role-based filtering when auth0MeData is not available
        const userWithSuperuser = {
          ...currentUser,
          is_superuser: (currentUser as ExtendedUser).is_superuser ?? false,
          roles: currentUser?.roles || [],
        };
        const filtered = getMenuItemsForRole(menuNavigation, userWithSuperuser as any);
        setFilteredMenu(filtered);
      } else {
        setFilteredMenu(menuNavigation);
      }
      setIsLoading(false);
    }
  }, [currentUser, userLoading, auth0MeData]);

  // Update active menu based on current route
  useEffect(() => {
    const currentPath = location.pathname;

    // Function to find the menu item that matches the current path.
    //
    // FIX: children are checked BEFORE the parent's own `path`.
    //
    // Several groups (User Management, Floor Plan Management, Reports,
    // Audit Management) intentionally give the *parent* the same `path`
    // as its *first* child (e.g. parent "User Management" -> '/users' and
    // first child "User List" -> '/users'). The previous version checked
    // `item.path === currentPath` first and returned immediately on a
    // match, so for these groups the parent always "won" the comparison
    // and the loop never even looked at the children. That meant
    // `activeMainMenu` was set to the parent's title instead of the
    // child's, so the first child row never showed as active/highlighted
    // (though the parent stayed expanded because of the `[parent.title]`
    // path below — it just had no `child` info to use).
    //
    // By checking children first, the more specific match (the child)
    // wins whenever paths collide, and we still fall back to a
    // parent-only match for items that have no matching child (e.g.
    // visiting '/admin/organization' directly with no child path match,
    // or items with no children at all like Dashboard/Profile).
    const findActiveMenuItem = (
      items: NavigationItem[]
    ): { parent?: NavigationItem; child?: NavigationItem } => {
      for (const item of items) {
        // Check children first — more specific than the parent path
        if (item.children) {
          for (const child of item.children) {
            if (child.path === currentPath) {
              return { parent: item, child };
            }
          }
        }

        // Only count this as a parent-only match if no child claimed the path
        if (item.path === currentPath) {
          return { parent: item };
        }
      }
      return {};
    };

    const { parent, child } = findActiveMenuItem(filteredMenu);

    if (child && parent) {
      // If we found a child match, set parent as active and expand it
      setActiveMainMenu(child.title);
      setExpandedMenus([parent.title]);
    } else if (parent) {
      // If we found a parent match, set it as active
      setActiveMainMenu(parent.title);
    }
  }, [location.pathname, filteredMenu]);

  // Collapse submenus when sidebar is collapsed
  useEffect(() => {
    if (collapsed) setExpandedMenus([]);
    // Drop any pending/open hover tooltip so it can't stay stuck open over the page
    if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    setHoveredItem(null);
    if (flyoutCloseTimeoutRef.current) clearTimeout(flyoutCloseTimeoutRef.current);
    setFlyoutOpen(false);
  }, [collapsed]);

  useEffect(() => {
    return () => {
      if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
      if (flyoutCloseTimeoutRef.current) clearTimeout(flyoutCloseTimeoutRef.current);
    };
  }, []);

  // Flyout submenu for parent items while collapsed. Closing is delayed a
  // little so the pointer can travel from the icon into the flyout panel.
  const cancelFlyoutClose = () => {
    if (flyoutCloseTimeoutRef.current) clearTimeout(flyoutCloseTimeoutRef.current);
  };
  const openFlyout = (item: NavigationItem, anchorEl: HTMLElement) => {
    cancelFlyoutClose();
    setFlyout({ item, anchorEl });
    setFlyoutOpen(true);
  };
  const closeFlyout = () => {
    cancelFlyoutClose();
    flyoutPinnedRef.current = false;
    setFlyoutOpen(false);
  };
  const scheduleFlyoutClose = () => {
    cancelFlyoutClose();
    flyoutCloseTimeoutRef.current = setTimeout(closeFlyout, 150);
  };

  // Handle menu item hover for tooltips
  const handleMenuItemMouseEnter = (title: string) => {
    if (collapsed) {
      if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
      hoverTimeoutRef.current = setTimeout(() => setHoveredItem(title), 200);
    }
  };
  const handleMenuItemMouseLeave = () => {
    if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    setHoveredItem(null);
  };

  const handleNavigate = (path: string, title: string) => {
    navigate(path);
    if (variant === 'temporary') onClose();
    setActiveMainMenu(title);
  };

  const toggleSubmenu = (title: string) => {
    // In the collapsed rail submenus open as a flyout instead (see openFlyout)
    if (collapsed) return;
    setExpandedMenus((prev) => (prev.includes(title) ? [] : [title]));
  };

  const isMenuExpanded = (title: string) =>
    expandedMenus.includes(title) && !collapsed;

  const handleCollapseToggle = () => {
    if (onToggleCollapse) onToggleCollapse();
    else console.warn('onToggleCollapse prop is not provided');
  };

  /**
   * FIX SUMMARY:
   *
   * 1) Default icon color was wrong: it used `theme.palette.primary.main`
   *    (== ACTIVE_COLOR) for the "not active" branch, so icons were always
   *    green no matter what. Replaced with DEFAULT_ICON_COLOR /
   *    DEFAULT_CHILD_ICON_COLOR — real neutral colors.
   *
   * 2) Icon color was set via inline `style={{ color }}`, which has higher
   *    CSS specificity than the `&:hover { '& .menu-icon': {...} }` rule
   *    defined in `sx`, so hover could never repaint the icon even after
   *    fixing (1). The icon now uses `color: 'inherit'` (set only through
   *    `sx`, no inline style), so it always tracks whatever color the
   *    parent <a>/Box row currently has.
   *
   * 3) Row color (text + icon, since icon inherits) is now controlled in
   *    exactly one place per row — the outer clickable Box's `sx.color` —
   *    default color at rest, ACTIVE_COLOR when `isActive`, and overridden
   *    to ACTIVE_COLOR on `&:hover` regardless of active state. Applied
   *    identically to parent rows (expanded + collapsed) and child rows.
   *
   * 4) Active-state matching fix lives in the `findActiveMenuItem`
   *    function above (children checked before the parent's own path) —
   *    see the comment there for the full explanation.
   */
  const renderMenuItem = (item: NavigationItem) => {
    // In the collapsed rail a parent also shows as active when one of its
    // children is the active page (the children themselves aren't visible)
    const isActive =
      activeMainMenu === item.title ||
      (collapsed && !!item.children?.some((child) => child.title === activeMainMenu));
    const hasChildren = !!item.children && item.children.length > 0;
    // Using hoveredItem in the component logic
    const isItemHovered = hoveredItem === item.title;
    const isFlyoutOpen = flyoutOpen && flyout?.item.title === item.title;

    const collapsedLink = (
      <Box
        component="a"
        onClick={(e: React.MouseEvent<HTMLElement>) => {
          if (!hasChildren) {
            handleNavigate(item.path, item.title);
          } else if (isFlyoutOpen && flyoutPinnedRef.current) {
            // Second click on the same parent closes the flyout (touch devices)
            closeFlyout();
          } else {
            // Hover may have opened it already; a click pins it open
            openFlyout(item, e.currentTarget);
            flyoutPinnedRef.current = true;
          }
        }}
        onMouseEnter={
          hasChildren
            ? (e: React.MouseEvent<HTMLElement>) => {
                if (isFlyoutOpen) {
                  cancelFlyoutClose();
                } else {
                  flyoutPinnedRef.current = false;
                  openFlyout(item, e.currentTarget);
                }
              }
            : undefined
        }
        onMouseLeave={hasChildren ? scheduleFlyoutClose : undefined}
        className={styles.collapsedMenuItem}
        sx={{
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          padding: '12px',
          justifyContent: 'center',
          borderRadius: '8px',
          transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
          color: isActive || isFlyoutOpen ? ACTIVE_COLOR : DEFAULT_ICON_COLOR,
          backgroundColor: isActive || isFlyoutOpen ? ACTIVE_BG : 'transparent',
          '&:hover': {
            backgroundColor: ACTIVE_BG,
            color: ACTIVE_COLOR,
            transform: 'scale(1.05)',
          },
        }}
      >
        <Box
          component="span"
          className="menu-icon"
          sx={{
            color: 'inherit',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '24px',
            height: '24px',
          }}
        >
          <Box sx={{
            color: 'inherit',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            '& svg': {
              width: '18px',
              height: '18px'
            }
          }}>
            {item.icon}
          </Box>
        </Box>
      </Box>
    );

    return (
      <li
        className={`${styles.menuItem} ${isActive ? 'active' : ''} ${hasChildren ? styles.hasChildren : ''}`}
        key={item.path}
        onMouseEnter={() => handleMenuItemMouseEnter(item.title)}
        onMouseLeave={handleMenuItemMouseLeave}
      >
        {collapsed && hasChildren ? (
          collapsedLink
        ) : collapsed ? (
          <Tooltip
            title={item.title}
            placement="right"
            arrow
            TransitionComponent={Fade}
            TransitionProps={{ timeout: 200 }}
            componentsProps={{
              tooltip: {
                sx: {
                  bgcolor: 'rgba(0, 0, 0, 0.9)',
                  fontSize: '0.75rem',
                  fontWeight: 500,
                  marginLeft: '8px',
                },
              },
              arrow: { sx: { color: 'rgba(0, 0, 0, 0.9)' } },
            }}
            open={isItemHovered}
            disableInteractive
          >
            {collapsedLink}
          </Tooltip>
        ) : (
          <Box
            component="a"
            onClick={() => {
              if (hasChildren) toggleSubmenu(item.title);
              else handleNavigate(item.path, item.title);
            }}
            sx={{
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              padding: '12px 16px',
              borderRadius: '8px',
              transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
              textDecoration: 'none',
              color: isActive ? ACTIVE_COLOR : DEFAULT_TEXT_COLOR,
              backgroundColor: isActive ? ACTIVE_BG : 'transparent',
              borderLeft: isActive ? `3px solid ${ACTIVE_COLOR}` : '3px solid transparent',
              '&:hover': {
                backgroundColor: ACTIVE_BG,
                color: ACTIVE_COLOR,
              },
            }}
          >
            <Box
              component="span"
              className="menu-icon"
              sx={{
                color: 'inherit',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '24px',
                height: '24px',
                marginRight: '16px',
              }}
            >
              <Box sx={{
                color: 'inherit',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                '& svg': {
                  width: '18px',
                  height: '18px'
                }
              }}>
                {item.icon}
              </Box>
            </Box>
            <Typography
              variant="body2"
              sx={{
                flex: 1,
                fontWeight: isActive ? 600 : 400,
                color: 'inherit',
                transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
                opacity: collapsed ? 0 : 1,
                transform: collapsed ? 'translateX(-10px)' : 'translateX(0)',
              }}
            >
              {item.title}
            </Typography>
            {hasChildren && !collapsed && (
              <Box className={styles.chevron} sx={{ color: 'inherit' }}>
                {isMenuExpanded(item.title) ? (
                  <ChevronLeftIcon fontSize="small" />
                ) : (
                  <ChevronRightIcon fontSize="small" />
                )}
              </Box>
            )}
          </Box>
        )}
      </li>
    );
  };

  const drawerContent = (
    <Box
      className={styles.drawerContainer}
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden',
        transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
        mt:8.7,
      }}
    >
      {/* Header section - logo moved to main header; this box now only holds the Add Asset button */}
      <Box className={`${styles.addAssetHeader} ${collapsed ? 'collapsed' : ''}`}>
        {!collapsed &&
          filteredMenu.some((item) => item.title === 'Assets Listing') &&
          canAdd('asset') && (
            <Box
              component="button"
              className="button button__solid--primary"
              onClick={() => navigate('/assets/create')}
              sx={{
                transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
                opacity: collapsed ? 0 : 1,
                transform: collapsed ? 'scale(0.8)' : 'scale(1)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '90%',
                minHeight: '55px',
                padding: '10px 20px',
                lineHeight: 1.2,
              }}
            >
              <AddIcon sx={{ width: '20px', height: '20px', marginRight: '8px' }} />
              <span style={{ fontSize: '24px', fontWeight: 600 }}>Add Asset</span>
            </Box>
          )}
        {collapsed &&
          filteredMenu.some((item) => item.title === 'Assets Listing') &&
          canAdd('asset') && (
            <Tooltip title="Add Asset" placement="right" disableInteractive>
              <Box
                component="button"
                className="button button__solid--primary"
                onClick={() => navigate('/assets/create')}
                sx={{
                  width: '40px',
                  height: '40px',
                  borderRadius: '50%',
                  padding: 0,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  minWidth: 'auto',
                  '& span': { display: 'none' },
                }}
              >
                <AddIcon sx={{ width: '16px', height: '16px' }} />
              </Box>
            </Tooltip>
          )}
      </Box>

      {/* Menu navigation */}
      <Box
        className={`${styles.menuScrollWrapper} ${collapsed ? 'collapsed' : ''}`}
        sx={{
          marginTop: '10px',
          flex: 1,
          overflowY: 'auto',
          overflowX: 'hidden',
          transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
        }}
      >
        <Box className={styles.menuWrapper}>
          {isLoading ? (
            <Box className={styles.loadingMenu}>
              <Typography variant="body2" color="text.secondary">
                {collapsed ? '...' : 'Loading menu...'}
              </Typography>
            </Box>
          ) : (
            <Box
              component="ul"
              className={`${styles.mainMenu} ${collapsed ? 'collapsed' : ''}`}
              sx={{
                listStyle: 'none',
                padding: 0,
                margin: 0,
                transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
              }}
            >
              {filteredMenu.map((item) => (
                <React.Fragment key={item.path}>
                  {renderMenuItem(item)}
                  {item.children &&
                    item.children.length > 0 &&
                    isMenuExpanded(item.title) && (
                      <Box
                        component="li"
                        className={styles.subMenuWrapper}
                        sx={{
                          overflow: 'hidden',
                          animation: 'slideDown 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                          '@keyframes slideDown': {
                            from: { maxHeight: 0, opacity: 0 },
                            to: { maxHeight: '500px', opacity: 1 },
                          },
                        }}
                      >
                        <Box
                          component="ul"
                          className={styles.subMenu}
                          sx={{
                            listStyle: 'none',
                            padding: collapsed ? '8px 0' : '8px 0 8px 48px',
                            margin: 0,
                            backgroundColor: 'rgba(0, 0, 0, 0.02)',
                            borderRadius: '0 0 8px 8px',
                          }}
                        >
                          {item.children.map((child) => {
                            const isChildActive = activeMainMenu === child.title;
                            return (
                            <Box
                              component="li"
                              key={child.path}
                              className={
                                isChildActive ? 'active' : ''
                              }
                              sx={{
                                marginBottom: '2px',
                                '&:last-child': { marginBottom: 0 },
                              }}
                              onMouseEnter={() =>
                                collapsed && handleMenuItemMouseEnter(child.title)
                              }
                              onMouseLeave={
                                collapsed ? handleMenuItemMouseLeave : undefined
                              }
                            >
                              <Tooltip
                                title={child.title}
                                placement="right"
                                arrow
                                TransitionComponent={Fade}
                                TransitionProps={{ timeout: 200 }}
                                componentsProps={{
                                  tooltip: {
                                    sx: {
                                      bgcolor: 'rgba(0, 0, 0, 0.9)',
                                      fontSize: '0.75rem',
                                      fontWeight: 500,
                                      marginLeft: collapsed ? '8px' : '0',
                                    },
                                  },
                                  arrow: { sx: { color: 'rgba(0, 0, 0, 0.9)' } },
                                }}
                                disableHoverListener={!collapsed}
                                disableInteractive
                              >
                                <Box
                                  component="a"
                                  onClick={() =>
                                    handleNavigate(child.path, child.title)
                                  }
                                  sx={{
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    padding: collapsed ? '8px' : '8px 16px',
                                    fontSize: '13px',
                                    color: isChildActive ? ACTIVE_COLOR : DEFAULT_CHILD_TEXT_COLOR,
                                    backgroundColor: isChildActive ? ACTIVE_BG : 'transparent',
                                    fontWeight: isChildActive ? 600 : 400,
                                    borderRadius: '6px',
                                    textDecoration: 'none',
                                    transition:
                                      'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                                    '&:hover': {
                                      backgroundColor: ACTIVE_BG,
                                      color: ACTIVE_COLOR,
                                    },
                                    justifyContent: collapsed
                                      ? 'center'
                                      : 'flex-start',
                                  }}
                                >
                                  <Box
                                    component="span"
                                    className="menu-icon"
                                    sx={{
                                      display: 'flex',
                                      alignItems: 'center',
                                      justifyContent: 'center',
                                      marginRight: collapsed ? 0 : '12px',
                                      width: '20px',
                                      height: '20px',
                                      color: 'inherit',
                                    }}
                                  >
                                    <Box sx={{
                                      color: 'inherit',
                                      display: 'flex',
                                      alignItems: 'center',
                                      justifyContent: 'center',
                                      '& svg': {
                                        width: '16px',
                                        height: '16px'
                                      }
                                    }}>
                                      {child.icon}
                                    </Box>
                                  </Box>
                                  {!collapsed && (
                                    <Typography variant="body2" sx={{ color: 'inherit', fontWeight: 'inherit' }}>
                                      {child.title}
                                    </Typography>
                                  )}
                                </Box>
                              </Tooltip>
                            </Box>
                            );
                          })}
                        </Box>
                      </Box>
                    )}
                </React.Fragment>
              ))}
            </Box>
          )}
        </Box>
      </Box>

      {/* Collapse/Expand button */}
      <Box
        sx={{
          padding: '16px',
          marginTop: 'auto',
          borderTop: '1px solid rgba(0, 0, 0, 0.05)',
          display: 'flex',
          justifyContent: 'center',
          transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
        }}
      >
        <Tooltip
          title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
          placement="right"
          arrow
          disableInteractive
        >
          <IconButton
            onClick={handleCollapseToggle}
            sx={{
              backgroundColor: 'rgba(0, 0, 0, 0.04)',
              transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
              '&:hover': {
                backgroundColor: ACTIVE_BG,
                color: ACTIVE_COLOR,
                transform: 'scale(1.05)',
              },
              '&:active': { transform: 'scale(0.95)' },
            }}
            size="small"
          >
            {collapsed ? (
              <ChevronRightIcon fontSize="small" />
            ) : (
              <ChevronLeftIcon fontSize="small" />
            )}
          </IconButton>
        </Tooltip>
      </Box>

      {/* App version */}
      <Fade in={!collapsed} timeout={400}>
        <Box
          sx={{
            padding: '16px',
            borderTop: '1px solid rgba(0, 0, 0, 0.05)',
            opacity: collapsed ? 0 : 1,
            transform: collapsed ? 'translateY(10px)' : 'translateY(0)',
            transition: 'all 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
          }}
        >
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ display: 'block', textAlign: 'center', fontWeight: 500 }}
          >
            Version 1.0.0
          </Typography>
        </Box>
      </Fade>

      {/* Collapsed-rail flyout submenu */}
      <Popper
        open={collapsed && flyoutOpen && !!flyout}
        anchorEl={flyout?.anchorEl}
        placement="right-start"
        transition
        modifiers={[{ name: 'offset', options: { offset: [0, 12] } }]}
        sx={{ zIndex: theme.zIndex.drawer + 2 }}
      >
        {({ TransitionProps }) => (
          <Fade {...TransitionProps} timeout={150}>
            <Paper
              elevation={6}
              onMouseEnter={cancelFlyoutClose}
              onMouseLeave={scheduleFlyoutClose}
              sx={{ minWidth: 200, borderRadius: '8px', overflow: 'hidden' }}
            >
              <ClickAwayListener
                onClickAway={(e) => {
                  // Clicks on the anchor icon are handled by its own onClick
                  if (flyout?.anchorEl.contains(e.target as Node)) return;
                  closeFlyout();
                }}
              >
                <Box>
                  <Typography
                    sx={{
                      px: 2,
                      py: 1.25,
                      fontSize: '14px',
                      fontWeight: 600,
                      color: DEFAULT_TEXT_COLOR,
                      borderBottom: '1px solid rgba(0, 0, 0, 0.08)',
                    }}
                  >
                    {flyout?.item.title}
                  </Typography>
                  <Box component="ul" sx={{ listStyle: 'none', m: 0, py: 0.5, px: 0 }}>
                    {flyout?.item.children?.map((child) => {
                      const isChildActive = activeMainMenu === child.title;
                      return (
                        <Box
                          component="li"
                          key={child.path}
                          onClick={() => {
                            closeFlyout();
                            handleNavigate(child.path, child.title);
                          }}
                          sx={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 1.5,
                            px: 2,
                            py: 1,
                            cursor: 'pointer',
                            fontSize: '13px',
                            color: isChildActive ? ACTIVE_COLOR : DEFAULT_CHILD_TEXT_COLOR,
                            backgroundColor: isChildActive ? ACTIVE_BG : 'transparent',
                            fontWeight: isChildActive ? 600 : 400,
                            transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                            '&:hover': {
                              backgroundColor: ACTIVE_BG,
                              color: ACTIVE_COLOR,
                            },
                            '& svg': { width: '16px', height: '16px' },
                          }}
                        >
                          <Box component="span" sx={{ display: 'flex', color: 'inherit' }}>
                            {child.icon}
                          </Box>
                          {child.title}
                        </Box>
                      );
                    })}
                  </Box>
                </Box>
              </ClickAwayListener>
            </Paper>
          </Fade>
        )}
      </Popper>
    </Box>
  );

  return (
    <Drawer
      variant={variant}
      open={open}
      onClose={onClose}
      ModalProps={{ keepMounted: true }} // prevents remount flashes on temporary drawers
      sx={{
        width: currentWidth,
        flexShrink: 0,
        '& .MuiDrawer-paper': {
          width: currentWidth,
          boxSizing: 'border-box',
          border: 'none',
          boxShadow: variant === 'temporary' ? theme.shadows[8] : 'none',
          overflowX: 'hidden',
          transition: 'width 0.4s cubic-bezier(0.4, 0, 0.2, 1)',
        },
      }}
    >
      {drawerContent}
    </Drawer>
  );
};

export default Sidebar;

// function useGetCurrentUserQuery(): { data: any; isLoading: any; } {
//   throw new Error('Function not implemented.');
// }
