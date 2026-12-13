import React from 'react';
import { useTranslation } from 'react-i18next';

/**
 * Sélecteur visuel des 4 modèles de tableaux d'honneur bilingues
 * (Prestige Royal, Moderne Épure, Académique Classique, Excellence Or).
 */
const HonorRollTemplatePicker = ({
  value,
  onChange,
  primaryColor = '#1B4FD8',
  secondaryColor = '#C2993D',
  disabled = false,
}) => {
  const { t } = useTranslation();

  const templates = [
    {
      id: 'prestige_royal',
      title: t('settings.tplPrestigeRoyalTitle', { defaultValue: 'Prestige Royal' }),
      desc: t('settings.tplPrestigeRoyalDesc', { defaultValue: 'Logo centré, double cadre arrondi, arabesques et sceau rosette' }),
      badge: t('settings.tplBadgeNoble', { defaultValue: 'Noble' }),
      accent: 'border-amber-400 bg-amber-50/40 text-amber-950',
      preview: 'royal',
    },
    {
      id: 'moderne_geometrique',
      title: t('settings.tplModerneTitle', { defaultValue: 'Moderne Épure' }),
      desc: t('settings.tplModerneDesc', { defaultValue: 'Colonne latérale couleur, mise en page éditoriale et sceau octogonal' }),
      badge: t('settings.tplBadgeMinimal', { defaultValue: 'Moderne' }),
      accent: 'border-blue-400 bg-blue-50/40 text-blue-950',
      preview: 'modern',
    },
    {
      id: 'academique_classique',
      title: t('settings.tplAcademiqueTitle', { defaultValue: 'Académique Classique' }),
      desc: t('settings.tplAcademiqueDesc', { defaultValue: "Bandeau d'en-tête plein, double logo symétrique et sceau perlé" }),
      badge: t('settings.tplBadgeTraditionnel', { defaultValue: 'Diplôme' }),
      accent: 'border-indigo-400 bg-indigo-50/40 text-indigo-950',
      preview: 'academic',
    },
    {
      id: 'excellence_or',
      title: t('settings.tplExcellenceTitle', { defaultValue: 'Excellence Or' }),
      desc: t('settings.tplExcellenceDesc', { defaultValue: 'Coins diagonaux prestige, pastilles bicolores et médaille lauriers' }),
      badge: t('settings.tplBadgeLegende', { defaultValue: 'Gala Or' }),
      accent: 'border-yellow-500 bg-yellow-50/40 text-yellow-950',
      preview: 'gold',
    },
  ];

  const pCol = primaryColor || '#1B4FD8';
  const sCol = secondaryColor || '#C2993D';

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      {templates.map((tpl) => {
        const isSelected = value === tpl.id;
        return (
          <button
            key={tpl.id}
            type="button"
            onClick={() => !disabled && onChange(tpl.id)}
            disabled={disabled}
            className={`group relative text-left p-3.5 rounded-2xl border-2 transition-all cursor-pointer ${
              isSelected
                ? `${tpl.accent} shadow-md ring-2 ring-primary/20 scale-[1.01]`
                : 'border-slate-200/90 hover:border-slate-300 bg-white hover:bg-slate-50/60'
            }`}
          >
            <div className="relative h-16 w-full rounded-lg border border-slate-200 bg-[#FCFBF7] overflow-hidden mb-2.5 shadow-2xs">
              {tpl.preview === 'royal' && (
                <div className="absolute inset-1 rounded border-2" style={{ borderColor: pCol }}>
                  <div className="absolute inset-1 rounded border flex flex-col items-center justify-center gap-1" style={{ borderColor: sCol }}>
                    <span className="w-3 h-3 rounded-full" style={{ backgroundColor: sCol }} />
                    <span className="w-12 h-1 rounded-full" style={{ backgroundColor: pCol }} />
                    <span className="w-16 h-0.5 rounded-full opacity-50" style={{ backgroundColor: sCol }} />
                  </div>
                </div>
              )}
              {tpl.preview === 'modern' && (
                <div className="flex h-full bg-white">
                  <div className="w-5 h-full shrink-0" style={{ backgroundColor: pCol }} />
                  <div className="w-0.5 h-full shrink-0" style={{ backgroundColor: sCol }} />
                  <div className="flex-1 p-2 flex flex-col justify-center gap-1.5">
                    <span className="w-10 h-1.5 rounded-full" style={{ backgroundColor: pCol }} />
                    <span className="w-14 h-1 rounded-full opacity-60" style={{ backgroundColor: sCol }} />
                    <span className="w-full h-2.5 rounded bg-slate-100" />
                  </div>
                </div>
              )}
              {tpl.preview === 'academic' && (
                <div className="absolute inset-1 border-2 flex flex-col overflow-hidden" style={{ borderColor: pCol }}>
                  <div className="h-4 w-full flex items-center justify-between px-1.5" style={{ backgroundColor: pCol }}>
                    <span className="w-2 h-2 rounded-full bg-white/80" />
                    <span className="w-8 h-1 rounded-full bg-white" />
                    <span className="w-2 h-2 rounded-full bg-white/80" />
                  </div>
                  <div className="h-0.5 w-full" style={{ backgroundColor: sCol }} />
                  <div className="flex-1 flex flex-col items-center justify-center gap-1">
                    <span className="w-12 h-1.5 rounded-full" style={{ backgroundColor: pCol }} />
                    <div className="flex gap-1">
                      <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                      <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                      <span className="w-4 h-2 border" style={{ borderColor: pCol }} />
                    </div>
                  </div>
                </div>
              )}
              {tpl.preview === 'gold' && (
                <div className="relative h-full w-full overflow-hidden">
                  <div className="absolute -top-3 -left-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                  <div className="absolute -top-3 -right-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                  <div className="absolute -bottom-3 -left-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                  <div className="absolute -bottom-3 -right-3 w-7 h-7 rotate-45" style={{ backgroundColor: pCol }} />
                  <div className="absolute inset-1.5 border-2 flex flex-col items-center justify-center gap-1" style={{ borderColor: sCol }}>
                    <span className="w-12 h-1.5 rounded-full" style={{ backgroundColor: sCol }} />
                    <span className="w-10 h-1 rounded-full" style={{ backgroundColor: pCol }} />
                  </div>
                </div>
              )}
            </div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-extrabold text-slate-900 tracking-tight">{tpl.title}</span>
              <span
                className="w-4 h-4 rounded-full border-2 flex items-center justify-center transition-all"
                style={{ borderColor: isSelected ? pCol : '#CBD5E1' }}
              >
                {isSelected && <span className="w-2 h-2 rounded-full" style={{ backgroundColor: pCol }} />}
              </span>
            </div>
            <span className="inline-block text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-white/80 border border-slate-200/60 text-slate-600 mb-1">
              {tpl.badge}
            </span>
            <p className="text-[11px] text-slate-500 leading-snug">{tpl.desc}</p>
          </button>
        );
      })}
    </div>
  );
};

export default HonorRollTemplatePicker;
