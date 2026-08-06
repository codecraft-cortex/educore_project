import React from 'react';
import { useAuth } from '../../context/AuthContext';
import SubjectStructureSettings from '../settings/SubjectStructureSettings';

/**
 * Hub dédié aux matières : offres école, attribution par classe (coef + taux),
 * affectation enseignants.
 */
export default function SubjectsHub() {
  const { effectiveRole } = useAuth();
  const isAdmin = effectiveRole === 'admin';
  return <SubjectStructureSettings isAdmin={isAdmin} />;
}
