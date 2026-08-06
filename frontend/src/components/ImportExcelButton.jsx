import React, { useRef, useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { useTranslation } from 'react-i18next';

/**
 * Bouton import Excel + lien template + message d'aide.
 */
export default function ImportExcelButton({
  label,
  importingLabel,
  templateLabel,
  hint,
  onImport,
  onDownloadTemplate,
  disabled = false,
  className = '',
}) {
  const { t } = useTranslation();
  const inputRef = useRef(null);
  const [importing, setImporting] = useState(false);
  const [downloading, setDownloading] = useState(false);

  const helpText = hint || t('common.importHint');

  const handlePick = () => {
    if (!disabled && !importing) inputRef.current?.click();
  };

  const handleFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !onImport) return;
    setImporting(true);
    try {
      await onImport(file);
    } finally {
      setImporting(false);
    }
  };

  const handleTemplate = async () => {
    if (!onDownloadTemplate || downloading) return;
    setDownloading(true);
    try {
      await onDownloadTemplate();
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className={`flex flex-col items-end gap-1.5 ${className}`.trim()}>
      <div className="flex flex-wrap items-center gap-2 justify-end">
        <input
          ref={inputRef}
          type="file"
          accept=".xlsx,.xls,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel"
          className="hidden"
          onChange={handleFile}
        />
        {onDownloadTemplate ? (
          <button
            type="button"
            onClick={handleTemplate}
            disabled={disabled || downloading}
            className="bg-white border border-gray-200 text-gray-700 px-3 py-2 rounded-xl font-medium hover:bg-gray-50 transition-all shadow-sm text-sm inline-flex items-center gap-2 disabled:opacity-60"
          >
            <Download className="w-4 h-4 text-gray-500" />
            {downloading ? '…' : (templateLabel || t('common.importTemplate'))}
          </button>
        ) : null}
        <button
          type="button"
          onClick={handlePick}
          disabled={disabled || importing}
          className="bg-white border border-gray-200 text-gray-700 px-4 py-2.5 rounded-xl font-medium hover:bg-gray-50 transition-all shadow-sm text-sm inline-flex items-center gap-2 disabled:opacity-60"
        >
          <Upload className="w-4 h-4 text-gray-500" />
          {importing ? (importingLabel || t('common.importing')) : label}
        </button>
      </div>
      {helpText ? (
        <p className="text-xs text-slate-500 max-w-sm text-right leading-snug">
          {helpText}
        </p>
      ) : null}
    </div>
  );
}
