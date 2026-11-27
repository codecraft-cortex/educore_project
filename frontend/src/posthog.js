import posthog from 'posthog-js'

const projectToken = import.meta.env.VITE_POSTHOG_KEY
const apiHost = import.meta.env.VITE_POSTHOG_HOST

export const isPostHogConfigured = Boolean(projectToken && apiHost)

if (!isPostHogConfigured) {
  if (import.meta.env.DEV) {
    const missingVariable = !projectToken ? 'VITE_POSTHOG_KEY' : 'VITE_POSTHOG_HOST'
    throw new Error(
      `${missingVariable} variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once ${missingVariable} is configured`,
    )
  }
} else {
  posthog.init(projectToken, {
    api_host: apiHost,
    defaults: '2026-08-30',
    logs: {
      serviceName: 'educore-saas-frontend',
      environment: import.meta.env.MODE,
    },
  })
}

export default posthog
