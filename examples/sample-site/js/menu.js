// Marks the page you are on in the menu.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("nav a").forEach(function (link) {
    if (link.href === location.href) link.setAttribute("aria-current", "page");
  });
});
