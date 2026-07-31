import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { Building2, ChevronRight } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import api from '../services/api';
import './Login.css';

const SelectSchool = () => {
  const { t } = useTranslation();
  const { affiliations, selectSchool, user, logout } = useAuth();
  const [error, setError] = useState('');
  const [loadingId, setLoadingId] = useState(null);
  const [schools, setSchools] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const navigate = useNavigate();

  const isPlatformAdmin =
    user?.is_platform_admin || user?.is_superuser || user?.role === 'super_admin';

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoadingList(true);
      try {
        if (isPlatformAdmin) {
          const { data } = await api.get('/superadmin/schools/', {
            params: { page_size: 100, status: 'all' },
          });
          const results = data?.results ?? (Array.isArray(data) ? data : []);
          if (!cancelled) {
            setSchools(
              results.map((s) => ({
                school_id: s.id,
                name: s.name,
                role: 'admin',
                role_display: t('roles.platformAdmin'),
              })),
            );
          }
        } else if (!cancelled) {
          setSchools(affiliations || []);
        }
      } catch {
        if (!cancelled) setSchools(affiliations || []);
      } finally {
        if (!cancelled) setLoadingList(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [isPlatformAdmin, affiliations, t]);

  const roleLabel = (role) => t(`roles.${role}`, { defaultValue: role });

  const handleSelect = async (schoolId) => {
    setError('');
    setLoadingId(schoolId);
    try {
      await selectSchool(schoolId);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.school_id?.[0] ||
        err.response?.data?.error ||
        t('errors.selectSchoolFailed'),
      );
    } finally {
      setLoadingId(null);
    }
  };

  const displayName = user?.first_name || user?.username;

  return (
    <div className="login-root" style={{ justifyContent: 'center', alignItems: 'center' }}>
      <div className="login-orb login-orb-1" aria-hidden="true" />
      <div className="login-orb login-orb-2" aria-hidden="true" />
      <div className="login-form-container glass-card" style={{ maxWidth: 440, width: '100%', margin: 24 }}>
        <div className="login-form-header">
          <img src={logo} alt="EduCore" style={{ height: 40, marginBottom: 12 }} />
          <h2 className="login-form-title">{t('selectSchool.title')}</h2>
          <p className="login-form-sub">
            {t('selectSchool.greeting', { name: displayName })}
          </p>
          <p className="login-form-sub" style={{ marginTop: 8 }}>
            {isPlatformAdmin ? t('selectSchool.platformNote') : t('selectSchool.affiliationNote')}
          </p>
        </div>

        {error && <div className="login-error">{error}</div>}

        {loadingList ? (
          <p className="login-form-sub">{t('selectSchool.loadingSchools')}</p>
        ) : (
          <ul style={{ listStyle: 'none', padding: 0, margin: '16px 0', display: 'flex', flexDirection: 'column', gap: 10 }}>
            {schools.map((a) => (
              <li key={a.school_id}>
                <button
                  type="button"
                  className="login-submit"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    textAlign: 'left',
                    background: 'rgba(255,255,255,0.08)',
                    color: 'inherit',
                  }}
                  disabled={loadingId !== null}
                  onClick={() => handleSelect(a.school_id)}
                >
                  <span style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <Building2 size={20} />
                    <span>
                      <strong style={{ display: 'block' }}>{a.name}</strong>
                      <small style={{ opacity: 0.7 }}>
                        {a.role_display || roleLabel(a.role)}
                      </small>
                    </span>
                  </span>
                  {loadingId === a.school_id ? (
                    <span className="login-spinner" />
                  ) : (
                    <ChevronRight size={18} />
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}

        {!loadingList && schools.length === 0 && (
          <p className="login-form-sub">{t('selectSchool.empty')}</p>
        )}

        {isPlatformAdmin ? (
          <button
            type="button"
            className="login-submit"
            style={{ marginBottom: 12 }}
            onClick={() => navigate('/superadmin', { replace: true })}
          >
            {t('selectSchool.goSuperadmin', {
              defaultValue: 'Console plateforme (superadmin)',
            })}
          </button>
        ) : null}

        <button type="button" className="login-forgot" onClick={() => logout().then(() => navigate('/login'))}>
          {t('common.logout')}
        </button>
      </div>
    </div>
  );
};

export default SelectSchool;
