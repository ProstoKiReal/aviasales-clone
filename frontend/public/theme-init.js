;(function () {
  try {
    var mode = localStorage.getItem('vueuse-color-scheme') || 'auto'
    var prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    var dark = mode === 'dark' || (mode !== 'light' && prefersDark)
    document.documentElement.classList.toggle('dark', dark)
    document.documentElement.style.colorScheme = dark ? 'dark' : 'light'
    var meta = document.querySelector('meta[name="theme-color"]')
    if (meta) meta.setAttribute('content', dark ? '#0a1424' : '#f5f7fb')
  } catch {
    // localStorage can be unavailable in privacy-restricted browsers.
  }
})()
