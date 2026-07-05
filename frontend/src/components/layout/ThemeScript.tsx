/**
 * Inline, render-blocking script that sets the theme before first paint to
 * avoid a flash of the wrong theme. Reads a persisted choice from localStorage,
 * falling back to the OS preference. Kept tiny and dependency-free on purpose.
 */
export function ThemeScript() {
  const script = `
    (function () {
      try {
        var stored = localStorage.getItem('swingscan-theme');
        var theme = stored || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);
        document.documentElement.classList.toggle('dark', theme === 'dark');
      } catch (e) {}
    })();
  `;
  return <script dangerouslySetInnerHTML={{ __html: script }} />;
}
