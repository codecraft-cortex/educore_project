import React, { useEffect, useState } from 'react';
import { ArrowLeft, Save, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { fetchClassesList, fetchStudentsList } from '../../services/classesService';
import { fetchAttendanceDetail, saveBulkAttendance } from '../../services/academicService';

const AttendanceTracking = () => {
  const { t } = useTranslation();

  const STATUS_OPTIONS = [
    { value: 'present', label: t('academics.attendancePresent'), className: 'bg-green-100 text-green-800 border-green-200' },
    { value: 'absent', label: t('academics.attendanceAbsent'), className: 'bg-red-100 text-red-800 border-red-200' },
    { value: 'late', label: t('academics.attendanceLate'), className: 'bg-yellow-100 text-yellow-800 border-yellow-200' },
    { value: 'excused', label: t('academics.attendanceExcused'), className: 'bg-blue-100 text-blue-800 border-blue-200' },
  ];

  const [classes, setClasses] = useState([]);
  const [classeId, setClasseId] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    fetchClassesList({ active: true })
      .then((data) => {
        const list = Array.isArray(data) ? data : data.results || [];
        setClasses(list);
        if (list[0]) setClasseId(String(list[0].id));
      })
      .catch(() => setError(t('errors.loadClasses')));
  }, [t]);

  const loadGrid = async () => {
    if (!classeId || !date) return;
    setLoading(true);
    setError('');
    setMessage('');
    try {
      const detail = await fetchAttendanceDetail({ classe: classeId, date });
      const byStudent = new Map();
      (detail.attendances || []).forEach((a) => {
        byStudent.set(a.student, a.status);
      });

      let students = [];
      if ((detail.attendances || []).length || (detail.not_pointed || []).length) {
        const pointed = (detail.attendances || []).map((a) => ({
          id: a.student,
          name: a.student_nom,
          matricule: a.student_matricule,
          status: a.status,
        }));
        const notPointed = (detail.not_pointed || []).map((s) => ({
          id: s.id,
          name: s.nom_complet,
          matricule: s.matricule,
          status: 'present',
        }));
        students = [...pointed, ...notPointed];
      } else {
        const data = await fetchStudentsList({ classe: classeId, page_size: 200, active: true });
        students = (data.results || []).map((s) => ({
          id: s.id,
          name: s.nom_complet,
          matricule: s.matricule,
          status: byStudent.get(s.id) || 'present',
        }));
      }
      setRows(students);
    } catch (err) {
      setError(err.response?.data?.error || t('academics.loadAttendanceFailed'));
      setRows([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (classeId && date) loadGrid();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classeId, date]);

  const handleStatusChange = (id, status) => {
    setRows((prev) => prev.map((r) => (r.id === id ? { ...r, status } : r)));
  };

  const markAll = (status) => {
    setRows((prev) => prev.map((r) => ({ ...r, status })));
  };

  const handleSave = async () => {
    if (!classeId || rows.length === 0) return;
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const result = await saveBulkAttendance({
        classe_id: Number(classeId),
        date,
        attendances: rows.map((r) => ({
          student_id: r.id,
          status: r.status,
        })),
      });
      setMessage(result.message || t('academics.attendanceSaved', { count: result.saved }));
      await loadGrid();
    } catch (err) {
      setError(err.response?.data?.error || t('academics.saveAttendanceFailed'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link to="/academics" className="p-2 bg-white rounded-full shadow-sm hover:bg-gray-50 text-gray-500">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{t('academics.attendancePageTitle')}</h1>
        </div>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving || rows.length === 0}
          className="bg-primary text-white px-5 py-2.5 rounded-lg font-medium hover:bg-primary-hover shadow-sm text-sm flex items-center disabled:opacity-60"
        >
          {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
          {t('academics.saveAttendance')}
        </button>
      </div>

      {(error || message) && (
        <div className={`rounded-lg px-4 py-3 text-sm ${error ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          {error || message}
        </div>
      )}

      <div className="glass-light p-4 rounded-xl flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.class')}</label>
          <select
            value={classeId}
            onChange={(e) => setClasseId(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
          >
            {classes.map((c) => (
              <option key={c.id} value={c.id}>{c.nom}</option>
            ))}
          </select>
        </div>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.date')}</label>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-lg sm:text-sm"
          />
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => markAll('present')} className="px-3 py-2 text-sm rounded-lg border bg-white">{t('academics.allPresent')}</button>
          <button type="button" onClick={() => markAll('absent')} className="px-3 py-2 text-sm rounded-lg border bg-white">{t('academics.allAbsent')}</button>
        </div>
      </div>

      <div className="glass-light rounded-xl overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-gray-500 flex items-center justify-center">
            <Loader2 className="w-5 h-5 mr-2 animate-spin" /> {t('common.loading')}
          </div>
        ) : (
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('common.student')}</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">{t('academics.colStatus')}</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {rows.map((row) => (
                <tr key={row.id}>
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">
                    {row.name}
                    <span className="block text-xs text-gray-400">{row.matricule}</span>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex flex-wrap gap-2">
                      {STATUS_OPTIONS.map((opt) => (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => handleStatusChange(row.id, opt.value)}
                          className={`px-3 py-1 rounded-full text-xs font-semibold border ${
                            row.status === opt.value ? opt.className : 'bg-white text-gray-500 border-gray-200'
                          }`}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={2} className="px-6 py-10 text-center text-sm text-gray-400">
                    {t('academics.noStudentsInClass')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default AttendanceTracking;
