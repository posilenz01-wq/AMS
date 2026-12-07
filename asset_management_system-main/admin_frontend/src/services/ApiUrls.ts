import { API_URL } from '@/config/api.config';

const getBaseUrl = () => {
  return API_URL;
};

export const BASE_URL = getBaseUrl();

export const ApiEndpoints = {
  // Auth endpoints
  auth: {
    validateInvitation: `${BASE_URL}/users/auth0/validate-invitation/`,
    setupPassword: `${BASE_URL}/users/auth0/setup-password/`,
  },

  // Asset endpoints
  assets: {
    base: `${BASE_URL}/assets`,
    list: `${BASE_URL}/assets/`,
    detail: (id: string) => `${BASE_URL}/assets/${id}/`,
    byCategory: (category: string) =>
      `${BASE_URL}/assets/category/${category}/`,
    byLocation: (location: string) =>
      `${BASE_URL}/assets/location/${location}/`,
    byStatus: (status: string) => `${BASE_URL}/assets/status/${status}/`,
    assign: (assetId: string) => `${BASE_URL}/assets/${assetId}/assign/`,
    unassign: (assetId: string) => `${BASE_URL}/assets/${assetId}/unassign/`,
  },

  // Asset Master endpoints
  assetMasters: {
    base: `${BASE_URL}/assets/master`,
    list: `${BASE_URL}/assets/master/`,
    detail: (id: string) => `${BASE_URL}/assets/master/${id}/`,
    referenceData: `${BASE_URL}/assets/master/reference-data/`,
  },

  // Manufacturer endpoints
  manufacturers: {
    base: `${BASE_URL}/assets/manufacturers`,
    list: `${BASE_URL}/assets/manufacturers/`,
    detail: (id: string) => `${BASE_URL}/assets/manufacturers/${id}/`,
  },

  // Model endpoints
  models: {
    base: `${BASE_URL}/master/models`,
    list: `${BASE_URL}/master/models/`,
    detail: (id: string) => `${BASE_URL}/master/models/${id}/`,
  },

  // Industry endpoints
  IndustryrtkQuery: {
    industries: {
      list: 'company/industries/',
      detail: (id: string) => `company/industries/${id}/`,
      history: (id: string) => `company/industries/${id}/history/`,
    },
  },

  boq: {
    base: `${BASE_URL}/master/boq`,
    list: `${BASE_URL}/master/boq/`,
    detail: (id: string) => `${BASE_URL}/master/boq/${id}/`,
  },

  // Company endpoints
  companies: {
    base: `${BASE_URL}/company/companies`,
    list: `${BASE_URL}/company/companies/`,
    detail: (id: string) => `${BASE_URL}/company/companies/${id}/`,
    hierarchy: `${BASE_URL}/company/companies/hierarchy/`,
    history: (id: string) => `${BASE_URL}/company/companies/${id}/history/`,
  },

  companylocation: {
    base: `${BASE_URL}/company/company/locations`,
    list: `${BASE_URL}/company/company/locations/`,
    detail: (id: string) => `${BASE_URL}/company/company/locations/${id}/`,
    hierarchy: `${BASE_URL}/company/company/locations/hierarchy/`,
  },
  // Department endpoints

  departments: {
    base: `${BASE_URL}/company/departments`,
    list: `${BASE_URL}/company/departments/`,
    detail: (id: string) => `${BASE_URL}/company/departments/${id}/`,
    hierarchy: `${BASE_URL}/company/departments/hierarchy/`,
  },

  // Asset Category endpoints
  assetCategories: {
    base: `${BASE_URL}/assets/asset-categories`,
    list: `${BASE_URL}/assets/asset-categories/`,
    detail: (id: string) => `${BASE_URL}/assets/asset-categories/${id}/`,
    hierarchy: `${BASE_URL}/assets/asset-categories/hierarchy/`,
  },

  // Asset Status endpoints
  assetStatuses: {
    base: `${BASE_URL}/assets/addon/asset-statuses`,
    list: `${BASE_URL}/assets/addon/asset-statuses/`,
    detail: (id: string) => `${BASE_URL}/assets/addon/asset-statuses/${id}/`,
  },

  // Asset Conditions endpoints
  assetConditions: {
    base: `${BASE_URL}/master/asset-conditions`,
    list: `${BASE_URL}/master/asset-conditions/`,
    detail: (id: string) => `${BASE_URL}/master/asset-conditions/${id}/`,
  },

  // Expense Types endpoints
  expenseTypes: {
    base: `${BASE_URL}/master/expense-types`,
    list: `${BASE_URL}/master/expense-types/`,
    detail: (id: string) => `${BASE_URL}/master/expense-types/${id}/`,
  },

  // Expense Categories endpoints
  expenseCategories: {
    base: `${BASE_URL}/master/expense-categories`,
    list: `${BASE_URL}/master/expense-categories/`,
    detail: (id: string) => `${BASE_URL}/master/expense-categories/${id}/`,
  },

  // Country endpoints
  countries: {
    base: `${BASE_URL}/master/countries`,
    list: `${BASE_URL}/master/countries/`,
    detail: (id: string) => `${BASE_URL}/master/countries/${id}/`,
    history: (id: string) => `${BASE_URL}/master/countries/${id}/history/`,
  },

  // State endpoints
  states: {
    base: `${BASE_URL}/master/states`,
    list: `${BASE_URL}/master/states/`,
    detail: (id: string) => `${BASE_URL}/master/states/${id}/`,
    history: (id: string) => `${BASE_URL}/master/states/${id}/history/`,
  },

  // Site endpoints
  siteEndpoints: {
    sites: {
      base: `${BASE_URL}/master/sites`,
      list: `${BASE_URL}/master/sites/`,
      detail: (id: string) => `${BASE_URL}/master/sites/${id}/`,
    },
    // other modules...
  },

  // Location endpoints
  LocationrtkQuery: {
    locations: {
      base: `${BASE_URL}/master/locations`,
      list: `${BASE_URL}/master/locations/`,
      all: `${BASE_URL}/master/locations/all/`,
      detail: (id: string) => `${BASE_URL}/master/locations/${id}/`,
      hierarchy: `${BASE_URL}/master/locations/hierarchy/`,
      assets: (locationId: string) =>
        `${BASE_URL}/master/locations/${locationId}/assets/`,
      byHierarchy: `${BASE_URL}/master/locations/by-hierarchy/`,
    },
  },

  // Supplier endpoints
  suppliers: {
    base: `${BASE_URL}/suppliers/suppliers`,
    list: `${BASE_URL}/suppliers/suppliers/`,
    detail: (id: string) => `${BASE_URL}/suppliers/suppliers/${id}/`,
  },

  // RTK Query endpoints (for Redux Toolkit Query API slices)
  rtkQuery: {
    industries: {
      getIndustries: 'getIndustries',
      getIndustryById: (id: string) => `getIndustry/${id}`,
      createIndustry: 'createIndustry',
      updateIndustry: (id: string) => `updateIndustry/${id}`,
      getIndustryHistory: (id: string) => `getIndustryHistory/${id}`,
    },
    companies: {
      getCompanies: 'getCompanies',
      getCompanyById: (id: string) => `getCompany/${id}`,
      createCompany: 'createCompany',
      updateCompany: (id: string) => `updateCompany/${id}`,
      getCompanyHierarchy: 'getCompanyHierarchy',
      getCompanyHistory: (id: string) => `getCompanyHistory/${id}`,
    },
    countries: {
      getCountries: 'getCountries',
      getCountryById: (id: string) => `getCountry/${id}`,
      createCountry: 'createCountry',
      updateCountry: (id: string) => `updateCountry/${id}`,
      getCountryHistory: (id: string) => `getCountryHistory/${id}`,
    },
    states: {
      getStates: 'getStates',
      getStateById: (id: string) => `getState/${id}`,
      createState: 'createState',
      updateState: (id: string) => `updateState/${id}`,
      getStateHistory: (id: string) => `getStateHistory/${id}`,
    },
    sites: {
      getSites: 'getSites',
      getSiteById: (id: string) => `getSite/${id}`,
      createSite: 'createSite',
      updateSite: (id: string) => `updateSite/${id}`,
    },
    locations: {
      getLocations: 'getLocations',
      getAllLocations: 'getAllLocations',
      getLocationById: (id: string) => `getLocation/${id}`,
      createLocation: 'createLocation',
      updateLocation: (id: string) => `updateLocation/${id}`,
      getLocationHierarchy: 'getLocationHierarchy',
      getLocationAssets: (id: string) => `getLocationAssets/${id}`,
      getLocationsByHierarchy: 'getLocationsByHierarchy',
    },
  },

  // Workflow endpoints
  workflows: {
    templates: {
      base: `${BASE_URL}/workflows/workflow-templates`,
      list: `${BASE_URL}/workflows/workflow-templates/`,
      detail: (id: string) => `${BASE_URL}/workflows/workflow-templates/${id}/`,
    },
    transactions: {
      base: `${BASE_URL}/workflows/workflow-transactions`,
      list: (() => {
        const url = `${BASE_URL}/workflows/workflow-transactions/`;
        console.log('Transaction list URL:', url);
        return url;
      })(),
      detail: (id: string) => {
        const url = `${BASE_URL}/workflows/workflow-transactions/${id}/`;
        console.log('Transaction detail URL:', url);
        return url;
      },
      approvalLevels: (id: string) => `${BASE_URL}/workflows/workflow-transactions/${id}/approval-levels/`,
      myTransactions: `${BASE_URL}/workflows/workflow-transactions/?my_transactions=true`,
    },
    approvalTasks: {
      base: `${BASE_URL}/workflows/approval-tasks`,
      list: `${BASE_URL}/workflows/approval-tasks/`,
      detail: (id: string) => `${BASE_URL}/workflows/approval-tasks/${id}/`,
      myTasks: `${BASE_URL}/workflows/approval-tasks/?my_tasks=true`,
    }
  },
  roles: {
    base: `${BASE_URL}/roles`,
    list: `${BASE_URL}/roles/`,
    detail: (id: string) => `${BASE_URL}/roles/${id}/`,
  },
  // Schedule management endpoints
  schedule: {
    activityTypes: {
      list: (companyId: string) => `${BASE_URL}/master/schedule/activity-types/`,
      detail: (companyId: string, id: string) => `${BASE_URL}/master/schedule/activity-types/${id}/`,
    },
    userGroups: {
      list: () => `${BASE_URL}/master/schedule/user-groups/`,
      detail: (id: string) => `${BASE_URL}/master/schedule/user-groups/${id}/`,
    },
    costTemplates: {
      list: (companyId: string) => `${BASE_URL}/master/schedule/cost-templates/`,
      detail: (companyId: string, id: string) => `${BASE_URL}/master/schedule/cost-templates/${id}/`,
    },
    checklistTemplates: {
      list: (companyId: string) => `${BASE_URL}/master/schedule/checklist-templates/`,
      detail: (companyId: string, id: string) => `${BASE_URL}/master/schedule/checklist-templates/${id}/`,
      canDelete: (companyId: string, id: string) => `${BASE_URL}/master/schedule/checklist-templates/${id}/`,
    },
    activities: {
      list: `${BASE_URL}/schedule/activities/`,
      detail: (id: string) => `${BASE_URL}/schedule/activities/${id}`,
      updateStatus: (id: string) => `${BASE_URL}/schedule/activities/${id}/update_status/`,
      assignUser: (id: string) => `${BASE_URL}/schedule/activities/${id}/assign_user/`,
      details: (id: string) => `${BASE_URL}/schedule/activities/${id}/details/`,
      access: (id: string) => `${BASE_URL}/schedule/activities/${id}/access/`,
      // Fix the generate activities endpoint to match the backend URL
      generate: `${BASE_URL}/schedules/generate-activities/`,
      pending: `${BASE_URL}/schedule/activities/pending/`,
      start: (id: string) => `${BASE_URL}/schedule/activities/${id}/start/`,
      pause: (id: string) => `${BASE_URL}/schedule/activities/${id}/pause/`,
      resume: (id: string) => `${BASE_URL}/schedule/activities/${id}/resume/`,
      complete: (id: string) => `${BASE_URL}/schedule/activities/${id}/complete/`,
      updateChecklist: (id: string) => `${BASE_URL}/schedule/activities/${id}/update_checklist/`,
    },
  },
  
  // Notification endpoints
  notifications: {
    list: `${BASE_URL}/notifications/api/`,
    unread: `${BASE_URL}/notifications/api/unread/`,
    unreadCount: `${BASE_URL}/notifications/api/unread/count/`,
    markAsRead: (id: string) => `${BASE_URL}/notifications/api/${id}/read/`,
    markAllAsRead: `${BASE_URL}/notifications/api/read-all/`,
    preferences: {
      list: `${BASE_URL}/notifications/api/preferences/`,
      getByType: `${BASE_URL}/notifications/api/preferences/?type=`,
      setPreference: `${BASE_URL}/notifications/api/preferences/`,
      test: `${BASE_URL}/notifications/api/test/`,
    },
  },
  dashboard: {
    config: `${BASE_URL}/reporting/dashboard/config/`,
    charts: (chartType: string) => `${BASE_URL}/reporting/dashboard/charts/${chartType}/`,
    export: `${BASE_URL}/reporting/dashboard/export/`,
    preferences: `${BASE_URL}/reporting/dashboard/preferences/`,
  },
  reports: {
    categories: `${BASE_URL}/reporting/api/reports/categories/`,
    assetTransferTypes: `${BASE_URL}/reporting/api/reports/asset-transfers/types/`,
    assetTransferData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-transfers/data/${reportType}/`,
    exportReport: (reportType: string) => `${BASE_URL}/reporting/api/reports/export-report/${reportType}/`,
    assetDisposalTypes: `${BASE_URL}/reporting/api/reports/asset-disposals/types/`,
    assetDisposalData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-disposals/data/${reportType}/`,
    assetLiveTypes: `${BASE_URL}/reporting/api/reports/asset-live/types/`,
    assetLiveData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-live/data/${reportType}/`,
    assetTaggingTypes: `${BASE_URL}/reporting/api/reports/asset-tagging/types/`,
    assetTaggingData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-tagging/data/${reportType}/`,
    assetValuationTypes: `${BASE_URL}/reporting/api/reports/asset-valuation/types/`,
    assetValuationData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-valuation/data/${reportType}/`,
    assetUtilizationTypes: `${BASE_URL}/reporting/api/reports/asset-utilization/types/`,
    assetUtilizationData: (reportType: string) => `${BASE_URL}/reporting/api/reports/asset-utilization/data/${reportType}/`,
    auditData: (reportType: string) => `${BASE_URL}/reporting/api/reports/audits/data/${reportType}/`,
    auditExport: (reportType: string) => `${BASE_URL}/reporting/api/reports/audits/export/${reportType}/`,
    activityCostData: `${BASE_URL}/reporting/api/reports/activity-costs/data/`,
    activityCostExport: `${BASE_URL}/reporting/api/reports/activity-costs/export/`,
    activitySLAData: `${BASE_URL}/reporting/api/reports/activity-sla/data/`,
    activitySLAExport: `${BASE_URL}/reporting/api/reports/activity-sla/export/`,
  },
};
