import Select from '../components/Select';
import React, { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { Building2, ChevronRight } from 'lucide-react';
import logo from '../assets/EduCore_Logo_Transparent.png';
import LanguageSelector from '../components/LanguageSelector';
import { useLanguagePreference } from '../hooks/useLanguagePreference';
import { homePathForRole } from '../utils/portal';
import '../public-theme.css';
import './Login.css';

const SelectSchool = () => {
  const { t } = useTranslation();
  const { languageCode, setLanguage } = useLanguagePreference();
  const { affiliations, selectSchool, user, logout } = useAuth();
  const [error, setError] = useState('');
  const [loadingKey, setLoadingKey] = useState(null);
  const [schoolId, setSchoolId] = useState('');
  const [role, setRole] = useState('');
  const navigate = useNavigate();

  const schools = affiliations || [];

  const selectedAff = useMemo(
    () => schools.find((a) => String(a.school_id) === String(schoolId)),
    [schools, schoolId],
  );

  const rolesForSchool = selectedAff?.roles?.length
    ? selectedAff.roles
    : selectedAff?.role
      ? [{ role: selectedAff.role, role_display: selectedAff.role_display }]
      : [];

  const roleLabel = (r) => t(`roles.${r}`, { defaultValue: r });

  const handleSchoolChange = (e) => {
    const id = e.target.value;
    setSchoolId(id);
    const aff = schools.find((a) => String(a.school_id) === String(id));
    const first = aff?.roles?.[0]?.role || aff?.role || '';
    setRole(aff?.roles?.length === 1 ? first : '');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!schoolId || !role) {
      setError(t('selectSchool.needSchoolAndRole'));
      return;
    }
    setError('');
    setLoadingKey(`${schoolId}:${role}`);
    try {
      await selectSchool(Number(schoolId), role);
      navigate(homePathForRole(role), { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.role?.[0] ||
        err.response?.data?.school_id?.[0] ||
        err.response?.data?.error ||
        t('errors.selectSchoolFailed'),
      );
    } finally {
      setLoadingKey(null);
    }
  };

  const displayName = user?.first_name || user?.username;

  return (
    <div className="login-root pub-root login-root--centered">
      <div className="login-orb login-orb-1" aria-hidden="true" />
      <div className="login-orb login-orb-2" aria-hidden="true" />

      <div className="login-right login-right--centered">
        <div className="login-form-container">
          <div className="login-form-header">
            <div className="login-form-head-row">
              <Link to="/" className="login-forgot-brand" aria-label={t('landing.brandHome')}>
                <img src={logo} alt="EduCore" className="login-forgot-logo" />
              </Link>
              <LanguageSelector
                compact
                value={languageCode}
                onChange={setLanguage}
                label={t('common.language')}
              />
            </div>
            <h2 className="login-form-title login-form-title--tight">
              {t('selectSchool.title')}
            </h2>
            <p className="login-form-sub">
              {t('selectSchool.greeting', { name: displayName })}
            </p>
            <p className="login-form-sub login-form-sub--spaced">
              {t('selectSchool.affiliationNote')}
            </p>
          </div>

          {error && <div className="login-error" role="alert">{error}</div>}

        <form onSubmit={handleSubmit} className="login-form">
          <label className="login-label" htmlFor="sel-school">
            {t('selectSchool.schoolLabel')}
          </label>
          <div className="login-input-wrap">
            <Building2 size={16} className="login-input-icon" aria-hidden="true" />
            <Select
              id="sel-school"
              className="login-input"
              value={schoolId}
              onChange={handleSchoolChange}
              required
            >
              <option value="">{t('selectSchool.chooseSchool')}</option>
              {schools.map((a) => (
                <option key={a.school_id} value={a.school_id}>{a.name}</option>
              ))}
            </Select>
          </div>

          <label className="login-label login-label--spaced" htmlFor="sel-role">
            {t('selectSchool.roleLabel')}
          </label>
          <Select
            id="sel-role"
            className="login-input"
            value={role}
            onChange={(e) => setRole(e.target.value)}
            disabled={!schoolId}
            required
          >
            <option value="">{t('selectSchool.chooseRole')}</option>
            {rolesForSchool.map((r) => (
              <option key={r.role} value={r.role}>
                {r.role_display || roleLabel(r.role)}
              </option>
            ))}
          </Select>

          <button
            type="submit"
            className="login-submit"
            disabled={Boolean(loadingKey) || !schoolId || !role}
          >
            {loadingKey ? <span className="login-spinner" aria-hidden="true" /> : null}
            {t('selectSchool.continue')}
            {!loadingKey && <ChevronRight size={18} aria-hidden="true" />}
          </button>
        </form>

        {schools.length === 0 && (
          <p className="login-form-sub">{t('selectSchool.empty')}</p>
        )}

        <div className="login-card-foot">
          <button type="button" className="login-forgot" onClick={() => logout().then(() => navigate('/login'))}>
            {t('common.logout')}
          </button>
          <p className="login-register">
            <Link to="/">{t('common.backToHome')}</Link>
          </p>
        </div>
        </div>
      </div>
    </div>
  );
};

export default SelectSchool;
