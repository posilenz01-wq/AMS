export const getScreenType = (eventType: string | undefined, entityType: string | undefined): string => {
  if (!eventType || !entityType) return '';
  return `${eventType}_${entityType}`;
};
