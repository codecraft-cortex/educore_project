/**
 * Helpers communs import/export Excel via l'API Django.
 */
import api from './api';
import { downloadBlob } from '../utils/format';

export const postExcelImport = async (url, file, extraFields = {}) => {
  const formData = new FormData();
  formData.append('fichier', file);
  Object.entries(extraFields).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      formData.append(key, value);
    }
  });
  const { data } = await api.post(url, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

export const downloadExcelTemplate = async (url, filename) => {
  const { data } = await api.get(url, { responseType: 'blob' });
  downloadBlob(data, filename);
};

export const formatImportResultMessage = (result, t) => {
  if (!result?.success) {
    return result?.error || t('common.importFailed');
  }
  const errCount = result.errors?.length || 0;
  let msg = t('common.importSuccess', {
    created: result.created ?? 0,
    updated: result.updated ?? 0,
    skipped: result.skipped ?? 0,
  });
  if (errCount > 0) {
    msg += `\n${t('common.importErrors', { count: errCount })}`;
    const preview = (result.errors || []).slice(0, 3)
      .map((e) => `L${e.ligne}: ${e.error}`)
      .join('\n');
    if (preview) msg += `\n${preview}`;
  }
  return msg;
};
