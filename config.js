(function () {
  const host = window.location.hostname;
  const isLocal = host === "localhost" || host === "127.0.0.1";

  window.AFRITECHMIND_API_BASE_URL =
    window.AFRITECHMIND_API_BASE_URL ||
    (isLocal
      ? "http://127.0.0.1:8000"
      : "https://REPLACE-WITH-YOUR-BACKEND.onrender.com");
})();
