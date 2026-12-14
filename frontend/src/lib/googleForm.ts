// Google Form that students must fill after registering on HackDrishti.
// Set VITE_GOOGLE_FORM_URL in Vercel env vars. The button is hidden until it is set.
export const GOOGLE_FORM_URL: string = (import.meta.env.VITE_GOOGLE_FORM_URL || '').trim()
export const GOOGLE_FORM_NOTE = 'Note: Your registration will be complete only after you fill out the Google Form.'
