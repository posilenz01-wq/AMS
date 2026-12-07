import * as yup from 'yup'

export const validateAllSchemas = async (
  schemas: yup.ObjectSchema<any>[],
  data: any
): Promise<{ isValid: boolean; errors: Record<string, string[]> }> => {
  const errors: Record<string, string[]> = {};
  let isValid = true;

  for (let i = 0; i < schemas.length; i++) {
    try {
      await schemas[i].validate(data, { abortEarly: false });
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        const schemaName = schemas[i].describe().label || `Schema ${i}`;
        errors[schemaName] = error.errors;
        isValid = false;
      }
    }
  }

  return { isValid, errors };
};
