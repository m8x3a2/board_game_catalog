// Небольшое клиентское поведение интерфейса каталога.

// Текущий год в подвале страницы.
const yearElement = document.getElementById("current-year");

if (yearElement) {
  yearElement.textContent = new Date().getFullYear();
}

// Подсветка пункта меню текущего раздела: выбирается ссылка с самым длинным
// совпадающим адресом, чтобы /reviews/statistics/ не подсвечивал «Отзывы».
const currentPath = window.location.pathname;
let activeLink = null;

document.querySelectorAll(".site-nav .nav-link").forEach((link) => {
  const linkPath = link.getAttribute("href");
  const matches = linkPath === "/"
    ? currentPath === "/"
    : currentPath.startsWith(linkPath);

  if (matches && (!activeLink || linkPath.length > activeLink.getAttribute("href").length)) {
    activeLink = link;
  }
});

if (activeLink) {
  activeLink.classList.add("active");
  activeLink.setAttribute("aria-current", "page");
}
