import React, { useEffect, useState } from 'react';
import { ArrowLeft, Save, Check, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import ImportExcelButton from '../../components/ImportExcelButton';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import {
  bulkSaveNotes,
  downloadNotesTemplate,
  fetchMatieres,
  fetchNotes,
  fetchPeriodes,
  importNotesFile,
} from '../../services/academicService';
import { formatImportResultMessage } from '../../services/excelImportService';
import { downloadBlob } from '../../utils/format';
import { localizedMatiereName } from '../../utils/localizedLabel';

const GradesEntry = () => {
  const { t, i18n } = useTranslation();
  const [classes, setClasses] = useState([]);
  const [matieres, setMatieres] = useState([]);
  const [periodes, setPeriodes] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [matiereId, setMatiereId] = useState('');
  const [periodeId, setPeriodeId] = useState('');
  const [grades, setGrades] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [isSaved, setIsSaved] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([fetchClassesList({ active: true }), fetchPeriodes({ type_periode: 'sequence' })])
      .then(([cls, per]) => {
        const classList = Array.isArray(cls) ? cls : cls.results || [];
        const periodeList = Array.isArray(per) ? per : per.results || [];
        setClasses(classList);
        setPeriodes(periodeList);
        if (classList[0]) setClasseId(String(classList[0].id));
        if (periodeList[0]) setPeriodeId(String(periodeList[0].id));
      })
      .catch(() => setError(t('academics.loadClassesPeriodsFailed')));
  }, [t]);

  useEffect(() => {
    if (!classeId) return;
    fetchMatieres({ classe: classeId })
      .then((data) => {
        const list = Array.isArray(data) ? data : data.results || [];
        setMatieres(list);
        setMatiereId(list[0] ? String(list[0].id) : '');
      })
      .catch(() => setMatieres([]));
  }, [classeId]);

  const loadGrid = async () => {
    if (!classeId || !matiereId || !periodeId) return;
    setLoading(true);
    setError('');
    setIsSaved(false);
    try {
      const [studentsData, notesData] = await Promise.all([
        fetchStudentsList({ classe: classeId, page_size: 200, active: true }),
        fetchNotes({ matiere: matiereId, periode: periodeId }),
      ]);
      const notes = Array.isArray(notesData) ? notesData : notesData.results || [];
      const byStudent = new Map(notes.map((n) => [n.student, n]));
      setGrades(
        (studentsData.results || []).map((s) => ({
          id: s.id,
          matricule: s.matricule,
          name: s.nom_complet,
          note: byStudent.get(s.id)?.note ?? '',
          note_max: byStudent.get(s.id)?.note_max ?? 20,
          appreciation: byStudent.get(s.id)?.appreciation || '',
        }))
      );
    } catch {
      setError(t('academics.loadGridFailed'));
      setGrades([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (classeId && matiereId && periodeId) loadGrid();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, matiereId, periodeId]);

  const handleGradeChange = (id, value) => {
    let numValue = value === '' ? '' : parseFloat(value);
    if (value !== '' && Number.isNaN(numValue)) return;
    if (typeof numValue === 'number') {
      if (numValue > 20) numValue = 20;
      if (numValue < 0) numValue = 0;
    }
    setGrades((prev) => prev.map((g) => (g.id === id ? { ...g, note: numValue } : g)));
    setIsSaved(false);
  };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      const payload = {
        matiere_id: Number(matiereId),
        periode_id: Number(periodeId),
        notes: grades
          .filter((g) => g.note !== '' && g.note !== null && g.note !== undefined)
          .map((g) => ({
            student_id: g.id,
            note: Number(g.note),
            note_max: Number(g.note_max) || 20,
            appreciation: g.appreciation || '',
          })),
      };
      if (payload.notes.length === 0) {
        setError(t('students.noNotesToSave'));
        return;
      }
      const result = await bulkSaveNotes(payload);
      setIsSaved(true);
      if (result.errors?.length) {
        setError(t('students.notesSavedPartial', { saved: result.saved, errors: result.errors.length }));
      }
      setTimeout(() => setIsSaved(false), 2500);
      await loadGrid();
    } catch (err) {
      setError(err.response?.data?.error || t('errors.saveFailed'));
    } finally {
      setSaving(false);
    }
  };

  const handleImportNotes = async (file) => {
    try {
      const result = await importNotesFile(file);
      alert(formatImportResultMessage(result, t));
      await loadGrid();
    } catch (err) {
      const data = err?.response?.data;
      alert(data?.error || data?.fichier?.[0] || t('common.importFailed'));
    }
  };

  const handleDownloadNotesTemplate = async () => {
    const blob = await downloadNotesTemplate();
    downloadBlob(blob, 'template_import_notes.xlsx');
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center space-x-4">
          <Link to="/academics" className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 text-gray-500">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{t('academics.gradesPageTitle')}</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ImportExcelButton
            label={t('common.importExcel')}
            importingLabel={t('common.importing')}
            templateLabel={t('common.importTemplate')}
            onImport={handleImportNotes}
            onDownloadTemplate={handleDownloadNotesTemplate}
          />
          <button
            type="button"
            onClick={handleSave}
            disabled={saving || grades.length === 0}
            className={`px-5 py-2.5 rounded-lg font-medium shadow-sm text-sm flex items-center disabled:opacity-60 ${
              isSaved ? 'bg-green-500 text-white' : 'bg-primary text-white hover:bg-primary-hover'
            }`}
          >
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : isSaved ? <Check className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
            {isSaved ? t('academics.savedSuccess') : t('academics.saveGrades')}
          </button>
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      <div className="glass-light p-6 rounded-xl flex flex-wrap gap-6 items-end">
        <div className="flex-1 min-w-[180px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
          <select value={classeId} onChange={(e) => setClasseId(e.target.value)} className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm">
            {classes.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}
          </select>
        </div>
        <div className="flex-1 min-w-[180px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.subject')}</label>
          <select value={matiereId} onChange={(e) => setMatiereId(e.target.value)} className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm">
            {matieres.map((m) => (
              <option key={m.id} value={m.id}>{localizedMatiereName(m, i18n.language)}</option>
            ))}
          </select>
        </div>
        <div className="flex-1 min-w-[180px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.period')}</label>
          <select value={periodeId} onChange={(e) => setPeriodeId(e.target.value)} className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm">
            {periodes.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}
          </select>
        </div>
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-gray-500 flex justify-center items-center">
            <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
          </div>
        ) : (
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.student')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('academics.gradeOutOf20')}</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {grades.map((g) => (
                <tr key={g.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">
                    {g.name}
                    <span className="block text-xs text-gray-400">{g.matricule}</span>
                  </td>
                  <td className="px-6 py-4">
                    <input
                      type="number"
                      min="0"
                      max="20"
                      step="0.25"
                      value={g.note}
                      onChange={(e) => handleGradeChange(g.id, e.target.value)}
                      className="w-24 px-3 py-2 border border-gray-300 rounded-lg text-sm"
                    />
                  </td>
                </tr>
              ))}
              {grades.length === 0 && (
                <tr>
                  <td colSpan={2} className="px-6 py-10 text-center text-sm text-gray-400">{t('academics.noStudents')}</td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>
      <p className="text-xs text-gray-400">
        {t('academics.gradesNote')}
      </p>
    </div>
  );
};

export default GradesEntry;
