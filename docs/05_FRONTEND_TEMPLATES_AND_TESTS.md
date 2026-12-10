# 05 — الواجهات (`static/`, `templates/`) والاختبارات (`tests/`)

يحتوي على الكود الكامل وشرح ملف CSS، جميع القوالب HTML، وملفات الاختبارات الآلية في `tests/`.

---
## `static/css/app.css`

**الشرح:** ملف التنسيق الكامل: متغيرات الألوان (نهاري/ليلي)، هيكل القائمة الجانبية `.shell`، بطاقات `.kpis`، مسار الأسطول `.lane`/`.road`/`.tile`، الجداول `.tw`، والخصائص المنطقية لدعم RTL/LTR.

```css
:root {
  --bg: #eef2f5;
  --panel: #ffffff;
  --ink: #0f2233;
  --mute: #5e7183;
  --line: #dde5ec;
  --side: #0f2233;
  --side2: #18354d;
  --amber: #f0a71f;
  --amberink: #7a4f00;
  --red: #d1403f;
  --redbg: #fdeceb;
  --grn: #17895f;
  --grnbg: #e5f5ee;
  --ambbg: #fff4de;
  --shadow: 0 1px 2px rgba(15, 34, 51, 0.06), 0 6px 18px rgba(15, 34, 51, 0.05);
  box-sizing: border-box;
  padding-top: env(safe-area-inset-top, 0px);
  padding-bottom: env(safe-area-inset-bottom, 0px);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0a1620;
    --panel: #122434;
    --ink: #e8eff5;
    --mute: #8da2b3;
    --line: #233a4e;
    --side: #07111a;
    --side2: #122434;
    --redbg: #3a1c1e;
    --grnbg: #10382b;
    --ambbg: #3b2d10;
    --amberink: #f5c566;
    --red: #ff7676;
    --grn: #43c797;
    color-scheme: dark;
  }
}

:root[data-theme="dark"] {
  --bg: #0a1620;
  --panel: #122434;
  --ink: #e8eff5;
  --mute: #8da2b3;
  --line: #233a4e;
  --side: #07111a;
  --side2: #122434;
  --redbg: #3a1c1e;
  --grnbg: #10382b;
  --ambbg: #3b2d10;
  --amberink: #f5c566;
  --red: #ff7676;
  --grn: #43c797;
  color-scheme: dark;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

html {
  scroll-padding-top: env(safe-area-inset-top, 0px);
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 400 14px/1.6 "Cairo", Tahoma, Arial, sans-serif;
  text-align: start;
}

button,
input,
select {
  font: inherit;
  color: inherit;
}

button {
  cursor: pointer;
}

a {
  color: inherit;
  text-decoration: none;
}

:focus-visible {
  outline: 2px solid var(--amber);
  outline-offset: 2px;
}

.num {
  direction: ltr;
  unicode-bidi: isolate;
  display: inline-block;
  font-variant-numeric: tabular-nums;
}

/* App Shell */
.shell {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  min-height: 100vh;
}

aside {
  background: var(--side);
  color: #c9d6e0;
  padding: 22px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  position: sticky;
  top: 0;
  height: 100vh;
}

.brand {
  display: flex;
  flex-direction: column;
  gap: 6px;
  align-items: flex-start;
  padding: 4px 8px 18px;
  border-bottom: 1px solid #ffffff1a;
  margin-bottom: 12px;
}

.brand-logo {
  width: 100%;
  max-width: 196px;
  height: auto;
  display: block;
}

.logo-dark {
  display: none;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .logo-light {
    display: none;
  }
  :root:not([data-theme="light"]) .logo-dark {
    display: block;
  }
}

:root[data-theme="dark"] .logo-light {
  display: none;
}

:root[data-theme="dark"] .logo-dark {
  display: block;
}

.logo {
  width: 42px;
  height: 42px;
  border-radius: 11px;
  background: var(--amber);
  display: grid;
  place-items: center;
  color: #0f2233;
  flex: none;
}

.brand b {
  display: block;
  color: #fff;
  font-size: 15px;
  font-weight: 800;
  line-height: 1.3;
}

.brand small {
  font-size: 11px;
  color: #8da2b3;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav .nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 11px;
  background: none;
  border: 0;
  border-radius: 10px;
  padding: 10px 12px;
  color: #c9d6e0;
  font-size: 13px;
  text-align: start;
}

.nav .nav-item:hover {
  background: var(--side2);
}

.nav .nav-item.on {
  background: var(--side2);
  color: #fff;
  font-weight: 700;
  box-shadow: inset -3px 0 0 var(--amber);
}

html[dir="ltr"] .nav .nav-item.on {
  box-shadow: inset 3px 0 0 var(--amber);
}

.nav .nav-item.muted {
  opacity: 0.65;
}

.nav svg {
  width: 18px;
  height: 18px;
  flex: none;
}

.nav .badge {
  margin-inline-start: auto;
  background: var(--red);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  border-radius: 20px;
  padding: 0 7px;
}

.nav .slice-tag {
  margin-inline-start: auto;
  background: rgba(255, 255, 255, 0.1);
  color: #8da2b3;
  font-size: 10px;
  font-weight: 600;
  border-radius: 20px;
  padding: 1px 7px;
}

.side-foot {
  margin-top: auto;
  font-size: 11px;
  color: #8da2b3;
  padding: 12px 8px 0;
  border-top: 1px solid #ffffff1a;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.side-user {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.side-user b {
  color: #fff;
  font-size: 12px;
  display: block;
}

.logout-btn {
  width: 100%;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #e8eff5;
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 600;
}

.logout-btn:hover {
  border-color: var(--amber);
  color: #fff;
}

/* Main Content */
main {
  padding: 24px 30px 44px;
  min-width: 0;
}

.top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 800;
}

h2 {
  margin: 0;
  font-size: 15px;
  font-weight: 800;
}

.sub {
  color: var(--mute);
  font-size: 12px;
  margin-top: 2px;
}

.top-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.chip {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 7px 12px;
  font-size: 12px;
  color: var(--mute);
  display: inline-flex;
  gap: 8px;
  align-items: center;
}

.live {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--grn);
  box-shadow: 0 0 0 4px #17895f33;
}

/* Cards & KPIs */
.card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 14px;
  box-shadow: var(--shadow);
  min-width: 0;
}

.pad {
  padding: 18px;
}

.kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}

.kpi {
  padding: 14px 16px;
  border-top: 3px solid var(--line);
}

.kpi.r {
  border-top-color: var(--red);
}

.kpi.a {
  border-top-color: var(--amber);
}

.kpi.g {
  border-top-color: var(--grn);
}

.kpi span {
  font-size: 12px;
  color: var(--mute);
}

.kpi strong {
  display: block;
  font-size: 30px;
  font-weight: 800;
  line-height: 1.2;
  margin: 2px 0;
}

.kpi em {
  font-style: normal;
  font-size: 11px;
  color: var(--mute);
}

.kpi.r em {
  color: var(--red);
}

.h {
  padding: 14px 18px 0;
}

.h small,
.mut {
  color: var(--mute);
  font-size: 11px;
  display: block;
}

/* Fleet Status Lane */
.lane {
  margin: 14px 0;
  padding-bottom: 16px;
}

.road {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  padding: 16px 18px 0;
  position: relative;
}

.road::before {
  content: "";
  position: absolute;
  inset-inline: 18px;
  top: 8px;
  border-top: 2px dashed var(--line);
}

.tile {
  background: var(--bg);
  border: 1.5px solid transparent;
  border-radius: 12px;
  padding: 11px 12px;
  text-align: start;
  position: relative;
}

.tile:hover {
  border-color: var(--line);
}

.tile.sel {
  border-color: var(--amber);
  background: var(--panel);
  box-shadow: var(--shadow);
}

.tile::after {
  content: "";
  position: absolute;
  top: -15px;
  inset-inline-start: 50%;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--c, var(--mute));
  border: 3px solid var(--panel);
  transform: translateX(50%);
}

html[dir="ltr"] .tile::after {
  transform: translateX(-50%);
}

.tile.ok {
  --c: var(--grn);
}

.tile.warn {
  --c: var(--amber);
}

.tile.bad {
  --c: var(--red);
}

.tile b {
  font-size: 14px;
  font-weight: 800;
  display: block;
}

.tile small {
  color: var(--mute);
  font-size: 11px;
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.eff {
  margin-top: 9px;
  font-size: 11px;
  color: var(--mute);
}

.eff i {
  display: block;
  height: 6px;
  border-radius: 6px;
  background: var(--line);
  margin-top: 4px;
  position: relative;
  overflow: hidden;
}

.eff i u {
  position: absolute;
  inset-block: 0;
  inset-inline-start: 0;
  background: var(--c, var(--grn));
}

.eff .d {
  font-weight: 700;
  font-size: 13px;
}

.tile.bad .d {
  color: var(--red);
}

.tile.ok .d {
  color: var(--grn);
}

.tile.warn .d {
  color: var(--amberink);
}

.detail {
  margin: 14px 18px 0;
  padding: 14px 16px;
  border: 1px dashed var(--line);
  border-radius: 12px;
  display: grid;
  grid-template-columns: 1.3fr repeat(3, 1fr) auto auto;
  gap: 14px;
  align-items: center;
}

.detail small {
  display: block;
  color: var(--mute);
  font-size: 11px;
}

.detail b {
  font-size: 16px;
  font-weight: 800;
}

/* Columns, Rows, Progress Bars */
.cols {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
  gap: 14px;
}

.cols2 {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(260px, 1fr);
  gap: 14px;
  align-items: start;
}

.row {
  display: grid;
  grid-template-columns: 5px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 12px 18px;
  border-top: 1px solid var(--line);
}

.h + div > .row:first-child,
.h + div > .mrow:first-child {
  margin-top: 10px;
}

.sev {
  width: 5px;
  height: 34px;
  border-radius: 5px;
  background: var(--amber);
}

.sev.hi {
  background: var(--red);
}

.row b {
  font-size: 13px;
  font-weight: 700;
  display: block;
}

.row small {
  color: var(--mute);
  font-size: 11px;
}

.btn {
  border: 1px solid var(--line);
  background: var(--panel);
  border-radius: 9px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.btn:hover {
  border-color: var(--amber);
}

.btn.pri {
  background: var(--amber);
  border-color: var(--amber);
  color: #0f2233;
  font-weight: 800;
}

.btn.dng {
  color: var(--red);
}

.mrow {
  padding: 10px 18px;
  border-top: 1px solid var(--line);
}

.mrow > div:first-child {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  margin-bottom: 6px;
  gap: 8px;
}

.mrow b {
  font-weight: 700;
}

.bar {
  height: 8px;
  border-radius: 8px;
  background: var(--line);
  overflow: hidden;
}

.bar u {
  display: block;
  height: 100%;
  border-radius: 8px;
  background: var(--grn);
}

.bar.w u {
  background: var(--amber);
}

.bar.b u {
  background: var(--red);
}

.bar.s {
  height: 6px;
  margin-top: 4px;
}

.bar.m u {
  background: var(--mute);
  opacity: 0.4;
}

.pill {
  display: inline-block;
  border-radius: 20px;
  padding: 1px 10px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}

.pill.ok {
  background: var(--grnbg);
  color: var(--grn);
}

.pill.warn {
  background: var(--ambbg);
  color: var(--amberink);
}

.pill.bad {
  background: var(--redbg);
  color: var(--red);
}

/* Tables & Forms */
.tw {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 10px;
  white-space: nowrap;
}

th {
  font-size: 11px;
  color: var(--mute);
  font-weight: 600;
  text-align: start;
  padding: 9px 18px;
  background: var(--bg);
}

td {
  padding: 11px 18px;
  border-top: 1px solid var(--line);
  font-size: 13px;
}

tfoot td {
  font-weight: 800;
  background: var(--bg);
}

.tools {
  display: flex;
  gap: 10px;
  padding: 14px 18px 0;
  flex-wrap: wrap;
}

input:not([type="file"]):not([type="checkbox"]),
select,
textarea {
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--bg);
  color: var(--ink);
  width: 100%;
}

.seg {
  display: flex;
  gap: 4px;
  background: var(--bg);
  padding: 4px;
  border-radius: 11px;
  margin-bottom: 16px;
}

.seg button,
.seg a {
  flex: 1;
  border: 0;
  background: none;
  border-radius: 8px;
  padding: 8px 6px;
  font-size: 13px;
  color: var(--mute);
  text-align: center;
}

.seg button.on,
.seg a.on {
  background: var(--panel);
  color: var(--ink);
  font-weight: 800;
  box-shadow: var(--shadow);
}

.fg {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.fl {
  display: grid;
  gap: 5px;
  align-content: start;
}

.fl.full {
  grid-column: 1 / -1;
}

.fl label,
.fl > span {
  font-size: 12px;
  font-weight: 600;
  color: var(--mute);
}

.acts {
  display: flex;
  gap: 8px;
  margin-top: 18px;
}

.chk {
  display: flex;
  gap: 10px;
  padding: 9px 0;
  border-top: 1px solid var(--line);
  font-size: 13px;
}

.chk:first-child {
  border: 0;
}

.chk i {
  font-style: normal;
  font-weight: 800;
  width: 18px;
  flex: none;
  text-align: center;
}

.chk .y {
  color: var(--grn);
}

.chk .n {
  color: var(--red);
}

.chk .z {
  color: var(--mute);
}

/* Auth Screen */
.auth-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 20px;
}

.auth-card {
  width: min(420px, 100%);
  padding: 26px;
}

.auth-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.alert-error {
  background: var(--redbg);
  color: var(--red);
  border: 1px solid rgba(209, 64, 63, 0.35);
  border-radius: 10px;
  padding: 10px 12px;
  margin-bottom: 14px;
  font-size: 12px;
  font-weight: 600;
}

/* Drawer & Toast */
.shade {
  position: fixed;
  inset: 0;
  background: #0a162099;
  z-index: 20;
}

.dr {
  position: fixed;
  z-index: 21;
  inset-block: 0;
  inset-inline-end: 0;
  width: min(440px, 94vw);
  background: var(--panel);
  box-shadow: 0 0 40px #0006;
  padding: 22px;
  overflow: auto;
  transform: translateX(-105%);
  transition: transform 0.25s;
}

html[dir="ltr"] .dr {
  transform: translateX(105%);
}

.dr.open,
html[dir="ltr"] .dr.open {
  transform: none;
}

.toast {
  position: fixed;
  inset-inline-start: 20px;
  bottom: calc(20px + env(safe-area-inset-bottom, 0px));
  background: var(--side);
  color: #fff;
  border-radius: 10px;
  padding: 10px 16px;
  font-size: 13px;
  opacity: 0;
  transform: translateY(8px);
  transition: 0.2s;
  pointer-events: none;
  max-width: 88vw;
  z-index: 30;
}

.toast.on {
  opacity: 1;
  transform: none;
}

@media (max-width: 980px) {
  .shell {
    display: block;
  }

  aside {
    position: static;
    height: auto;
    flex-direction: row;
    align-items: center;
    overflow-x: auto;
    padding: 10px 12px;
  }

  .brand {
    border: 0;
    margin: 0;
    padding: 0 8px;
  }

  .brand small,
  .side-foot {
    display: none;
  }

  .nav {
    flex-direction: row;
    gap: 4px;
  }

  .nav .nav-item {
    width: auto;
    white-space: nowrap;
  }

  .nav .nav-item.on,
  html[dir="ltr"] .nav .nav-item.on {
    box-shadow: inset 0 -3px 0 var(--amber);
  }

  main {
    padding: 18px 14px 40px;
  }

  .kpis {
    grid-template-columns: repeat(2, 1fr);
  }

  .cols,
  .cols2 {
    grid-template-columns: 1fr;
  }

  .road {
    grid-template-columns: repeat(3, 1fr);
    row-gap: 24px;
  }

  .detail {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 520px) {
  .road {
    grid-template-columns: repeat(2, 1fr);
  }

  .road::before,
  .tile::after {
    display: none;
  }

  .row {
    grid-template-columns: 5px minmax(0, 1fr);
  }

  .row .btn {
    grid-column: 2;
    justify-self: start;
  }

  .fg {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
  }
}
```

---
## `templates/base.html`

**الشرح:** القالب الرئيسي المشترك: `<html lang=... dir=...>`, الشعار المتغير حسب اللغة، القائمة الجانبية حسب الصلاحية، أزرار تصدير Excel واللغة والمظهر.

```html
{% load static ui_i18n %}
<!DOCTYPE html>
<html lang="{{ ui_lang|default:'ar' }}" dir="{{ ui_dir|default:'rtl' }}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{% block title %}{% bi "مركز التحكم في أسطول النقل الثقيل" "Heavy Fleet Control Center" %}{% endblock %}</title>
  <link rel="icon" type="image/svg+xml" href="{% static 'img/icon-amber.svg' %}">
  <link rel="apple-touch-icon" href="{% static 'img/icon-512.png' %}">
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{% static 'css/app.css' %}">
  <script src="{% static 'js/htmx.min.js' %}" defer></script>
  <script>
    (function () {
      try {
        var t = localStorage.getItem("fl-theme");
        if (t === "dark" || t === "light") {
          document.documentElement.setAttribute("data-theme", t);
        }
      } catch (e) {}
    })();
  </script>
</head>
<body>
  {% if user.is_authenticated %}
  <div class="shell">
    <aside>
      <div class="brand">
        {% if ui_lang == 'en' %}
          <img src="{% static 'img/logo-en-dark.svg' %}" alt="Fleet Control Center" class="brand-logo">
        {% else %}
          <img src="{% static 'img/logo-ar-dark.svg' %}" alt="مركز تحكم الأسطول" class="brand-logo">
        {% endif %}
        <small>{{ request.tenant.name|default:"Fleet Control" }}</small>
      </div>

      <nav class="nav" aria-label="{% bi 'التنقل الرئيسي' 'Main navigation' %}">
        {% if user.can_view_management %}
        <a href="{% url 'core:management_home' %}" class="nav-item {% if active_nav == 'management' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/>
            <rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/>
          </svg>
          <span>{% bi "نظرة عامة" "Overview" %}</span>
        </a>
        {% endif %}

        <a href="{% url 'fleet:list' %}" class="nav-item {% if active_nav == 'fleet' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M3 7h11v11H3zM14 11h4l3 3v4h-7z"/><circle cx="7.5" cy="18" r="2"/><circle cx="17.5" cy="18" r="2"/>
          </svg>
          <span>{% bi "الشاحنات" "Trucks" %}</span>
        </a>

        <a href="{% url 'core:operations_home' %}" class="nav-item {% if active_nav == 'operations' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8M8 12h8"/>
          </svg>
          <span>{% bi "تسجيل حركة" "Log entry" %}</span>
        </a>

        {% if user.can_approve %}
        <a href="{% url 'operations:review' %}" class="nav-item {% if active_nav == 'review' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="m5 12 4 4L19 6"/>
          </svg>
          <span>{% bi "المراجعة والاعتماد" "Review & approval" %}</span>
        </a>
        {% endif %}

        <a href="{% url 'maintenance:list' %}" class="nav-item {% if active_nav == 'maintenance' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M14.7 6.3a5 5 0 0 0-6.4 6.4L3 18l3 3 5.3-5.3a5 5 0 0 0 6.4-6.4l-3 3-3-3z"/>
          </svg>
          <span>{% bi "الصيانة" "Maintenance" %}</span>
        </a>

        {% if user.can_view_management %}
        <a href="{% url 'audit:list' %}" class="nav-item {% if active_nav == 'audit' %}on{% endif %}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>
          </svg>
          <span>{% bi "سجل التدقيق" "Audit log" %}</span>
        </a>
        {% endif %}
      </nav>

      <div class="side-foot">
        <div class="side-user">
          <div>
            <b>{{ user.display_name }}</b>
            <span>{{ user.get_role_display }}</span>
          </div>
        </div>
        <form method="post" action="{% url 'accounts:logout' %}">
          {% csrf_token %}
          <button type="submit" class="logout-btn">{% bi "تسجيل الخروج" "Sign out" %}</button>
        </form>
      </div>
    </aside>

    <main>
      <div class="top">
        <div>
          <h1>{% block page_title %}{% bi "مركز التحكم" "Control Center" %}{% endblock %}</h1>
          <div class="sub">{% block page_subtitle %}{{ request.tenant.name }}{% endblock %}</div>
        </div>
        <div class="top-actions">
          <span class="chip"><i class="live"></i> {% bi "متصل" "Connected" %} · {{ request.tenant.name }}</span>
          <span class="chip">{{ user.get_role_display }}</span>
          {% block export_button %}{% endblock %}
          <form method="post" action="{% url 'core:toggle_language' %}" style="display: inline;">
            {% csrf_token %}
            <input type="hidden" name="next" value="{{ request.get_full_path }}">
            <button type="submit" class="btn" aria-label="Language">{% bi "English" "العربية" %}</button>
          </form>
          <button type="button" class="btn" id="theme-toggle" aria-label="{% bi 'تبديل المظهر' 'Toggle theme' %}">{% bi "المظهر" "Theme" %}</button>
        </div>
      </div>

      {% if messages %}
        {% for message in messages %}
          <div class="card pad" style="margin-bottom: 14px; border-inline-start: 4px solid {% if message.tags == 'error' %}var(--red){% else %}var(--grn){% endif %};">
            <b>{{ message }}</b>
          </div>
        {% endfor %}
      {% endif %}

      {% block content %}{% endblock %}
    </main>
  </div>
  {% else %}
    {% block auth_content %}{% endblock %}
  {% endif %}

  <div class="toast" id="toast" role="status"></div>
  <script>
    (function () {
      var btn = document.getElementById("theme-toggle");
      if (!btn) return;
      btn.addEventListener("click", function () {
        var cur = document.documentElement.getAttribute("data-theme");
        var next = cur === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        try { localStorage.setItem("fl-theme", next); } catch (e) {}
      });
    })();
  </script>
</body>
</html>
```

---
## `templates/accounts/login.html`

**الشرح:** صفحة تسجيل الدخول ثنائية اللغة مع تبديل تلقائي للشعار حسب الوضع النهاري والليلي.

```html
{% extends "base.html" %}
{% load static ui_i18n %}

{% block title %}{% bi "تسجيل الدخول — مركز تحكم الأسطول" "Sign in — Fleet Control Center" %}{% endblock %}

{% block auth_content %}
<div class="auth-page">
  <div class="card auth-card">
    <div style="display: flex; justify-content: flex-end; margin-bottom: 10px;">
      <form method="post" action="{% url 'core:toggle_language' %}">
        {% csrf_token %}
        <input type="hidden" name="next" value="{{ request.get_full_path }}">
        <button type="submit" class="btn" aria-label="Language">{% bi "English" "العربية" %}</button>
      </form>
    </div>

    <div class="auth-head" style="flex-direction: column; align-items: flex-start;">
      {% if ui_lang == 'en' %}
        <img src="{% static 'img/logo-en.svg' %}" alt="Fleet Control Center" class="brand-logo logo-light">
        <img src="{% static 'img/logo-en-dark.svg' %}" alt="Fleet Control Center" class="brand-logo logo-dark">
      {% else %}
        <img src="{% static 'img/logo-ar.svg' %}" alt="مركز تحكم الأسطول" class="brand-logo logo-light">
        <img src="{% static 'img/logo-ar-dark.svg' %}" alt="مركز تحكم الأسطول" class="brand-logo logo-dark">
      {% endif %}
      <div>
        <h1 style="font-size: 18px; margin-top: 6px;">{% bi "تسجيل الدخول" "Sign in" %}</h1>
      </div>
    </div>

    {% if form.non_field_errors %}
      <div class="alert-error" role="alert">
        {% for err in form.non_field_errors %}
          <div>{{ err }}</div>
        {% endfor %}
      </div>
    {% endif %}

    <form method="post" novalidate>
      {% csrf_token %}
      <div class="fl" style="margin-bottom: 12px;">
        <label for="{{ form.username.id_for_label }}">{% bi "اسم المستخدم" "Username" %}</label>
        {{ form.username }}
        {% if form.username.errors %}
          <div class="alert-error">{{ form.username.errors }}</div>
        {% endif %}
      </div>

      <div class="fl" style="margin-bottom: 18px;">
        <label for="{{ form.password.id_for_label }}">{% bi "كلمة المرور" "Password" %}</label>
        {{ form.password }}
        {% if form.password.errors %}
          <div class="alert-error">{{ form.password.errors }}</div>
        {% endif %}
      </div>

      <button type="submit" class="btn pri" style="width: 100%; padding: 10px 14px; font-size: 14px;">
        {% bi "دخول إلى النظام" "Sign in" %}
      </button>
    </form>
  </div>
</div>
{% endblock %}
```

---
## `templates/core/management_home.html`

**الشرح:** واجهة نظرة عامة للمالك: مؤشرات الأداء الحية، مسار الشاحنات، الأولويات، وأقرب مواعيد الصيانة.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "نظرة عامة — مركز تحكم الأسطول" "Overview — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "نظرة عامة" "Overview" %}{% endblock %}
{% block page_subtitle %}{% bi "ما يحتاج قرارك اليوم" "What needs your decision today" %} — {{ request.tenant.name }}{% endblock %}
{% block export_button %}<a href="{% url 'core:management_export' %}" class="btn pri">⬇ {% bi "تصدير Excel" "Export Excel" %}</a>{% endblock %}

{% block content %}
<div class="kpis">
  <div class="card kpi r">
    <span>{% bi "حالات تحتاج تدخلًا" "Cases needing action" %}</span>
    <strong class="num">{{ total_alerts }}</strong>
    <em>{{ overdue_maint }} {% bi "صيانة متأخرة" "overdue service" %}</em>
  </div>
  <div class="card kpi a">
    <span>{% bi "صيانة متأخرة أو قريبة" "Service overdue or near" %}</span>
    <strong class="num">{{ overdue_maint|add:near_maint }}</strong>
    <em>{{ overdue_maint }} {% bi "تجاوزت الموعد" "past due" %}</em>
  </div>
  <div class="card kpi a">
    <span>{% bi "حركات بانتظار الاعتماد" "Entries awaiting approval" %}</span>
    <strong class="num">{{ pending_count }}</strong>
    <em>{% bi "جاهزة للمراجعة" "ready for review" %}</em>
  </div>
  <div class="card kpi g">
    <span>{% bi "إجمالي الشاحنات" "Total trucks" %}</span>
    <strong class="num">{{ trucks|length }}</strong>
    <em>{{ request.tenant.name }}</em>
  </div>
</div>

<section class="card lane">
  <div class="h">
    <h2>{% bi "حالة الأسطول الآن" "Fleet status now" %}</h2>
    <small>{% bi "ملخص مباشر لوضع الشاحنات ومواعيد الصيانة" "Live truck status and service schedule" %}</small>
  </div>
  <div class="road">
    {% for truck in trucks|slice:":6" %}
    <div class="tile {{ truck.computed_status }} {% if forloop.first %}sel{% endif %}">
      <b class="num">{{ truck.code }}</b>
      <small>{{ truck.driver.name|default:truck.plate_number }}</small>
      <div class="eff">
        {% bi "المتبقي للصيانة" "Service left" %}
        <span class="d num">{{ truck.remaining_service_km }} {% bi "كم" "km" %}</span>
      </div>
    </div>
    {% empty %}
    <div class="tile ok sel">
      <b class="num">TR----</b>
      <small>{% bi "لا توجد شاحنات بعد" "No trucks yet" %}</small>
      <div class="eff">{% bi "أضف شاحنة من صفحة الشاحنات" "Add a truck from the Trucks page" %}</div>
    </div>
    {% endfor %}
  </div>
  <div class="detail">
    <div>
      <b>{{ request.tenant.name }}</b>
      <small>{% bi "انحراف الوقود المسموح" "Allowed fuel variance" %}: {{ company_settings.fuel_variance_pct }}%</small>
    </div>
    <div>
      <small>{% bi "حد اعتماد المصروف" "Large expense limit" %}</small>
      <b class="num">{{ company_settings.large_expense_approval_limit }}</b>
    </div>
    <div>
      <small>{% bi "حركات بانتظار المراجعة" "Pending entries" %}</small>
      <b class="num">{{ pending_count }}</b>
    </div>
    <div>
      <small>{% bi "إجمالي الشاحنات" "Total trucks" %}</small>
      <b class="num">{{ trucks|length }}</b>
    </div>
    <a href="{% url 'operations:review' %}" class="btn pri">{% bi "المراجعة والاعتماد" "Review & approval" %}</a>
    <a href="{% url 'core:operations_home' %}" class="btn">{% bi "تسجيل حركة" "Log entry" %}</a>
  </div>
</section>

<div class="cols">
  <section class="card" style="padding-bottom: 6px;">
    <div class="h">
      <h2>{% bi "الأولويات" "Priorities" %}</h2>
      <small>{% bi "الأخطر أولاً — مركز الإجراءات اليومي" "Most serious first" %}</small>
    </div>
    <div>
      {% if pending_count > 0 %}
      <div class="row">
        <span class="sev hi"></span>
        <div>
          <b>{% bi "توجد" "There are" %} {{ pending_count }} {% bi "حركة بانتظار المراجعة والاعتماد" "entries awaiting review" %}</b>
          <small>{% bi "راجع المستندات والعدادات قبل الاعتماد" "Check documents and odometer before approving" %}</small>
        </div>
        <a href="{% url 'operations:review' %}" class="btn pri">{% bi "افتح المراجعة" "Open review" %}</a>
      </div>
      {% endif %}
      {% if overdue_maint > 0 %}
      <div class="row">
        <span class="sev hi"></span>
        <div>
          <b>{% bi "توجد" "There are" %} {{ overdue_maint }} {% bi "شاحنة متأخرة عن موعد الصيانة" "trucks overdue for service" %}</b>
          <small>{% bi "تجاوزت قراءة العداد المحددة للصيانة الدورية" "Exceeded scheduled service odometer" %}</small>
        </div>
        <a href="{% url 'maintenance:list' %}" class="btn pri">{% bi "افتح الصيانة" "Open maintenance" %}</a>
      </div>
      {% endif %}
      {% if pending_count == 0 and overdue_maint == 0 %}
      <div class="row">
        <span class="sev"></span>
        <div>
          <b>{% bi "لا توجد تنبيهات عاجلة حالياً" "No urgent alerts right now" %}</b>
          <small>{% bi "يمكنك إضافة شاحنات أو تسجيل حركات جديدة" "You can add trucks or log new entries" %}</small>
        </div>
        <a href="{% url 'fleet:list' %}" class="btn">{% bi "إدارة الشاحنات" "Manage trucks" %}</a>
      </div>
      {% endif %}
    </div>
  </section>

  <section class="card" style="padding-bottom: 8px;">
    <div class="h">
      <h2>{% bi "الصيانة الدورية" "Service schedule" %}</h2>
      <small>{% bi "أقرب الشاحنات لموعد الصيانة" "Trucks closest to service due" %}</small>
    </div>
    <div>
      {% for truck in sorted_trucks %}
      <div class="mrow">
        <div>
          <b><span class="num">{{ truck.code }}</span> · {{ truck.driver.name|default:truck.plate_number }}</b>
          <span class="num">{{ truck.remaining_service_km }} {% bi "كم" "km" %}</span>
        </div>
        <div class="bar {% if truck.remaining_service_km < 0 %}b{% elif truck.remaining_service_km < 1500 %}w{% endif %}">
          <u style="width: 75%;"></u>
        </div>
      </div>
      {% empty %}
      <p class="mut" style="padding: 14px 18px;">{% bi "لا توجد شاحنات مسجلة." "No trucks registered." %}</p>
      {% endfor %}
    </div>
  </section>
</div>
{% endblock %}
```

---
## `templates/core/operations_home.html`

**الشرح:** واجهة تسجيل الحركة: تبويبات (وقود / عداد / مصروف)، نموذج الإدخال، ولوحة فحوصات ما قبل الحفظ.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "تسجيل حركة — مركز تحكم الأسطول" "Log entry — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "تسجيل حركة" "Log entry" %}{% endblock %}
{% block page_subtitle %}{% bi "سجّل العداد والوقود والمصروفات. تُحفظ كمسودة حتى تُعتمد" "Log odometer, fuel and expenses. Saved as draft until approved" %} — {{ request.tenant.name }}{% endblock %}

{% block content %}
<div class="cols2">
  <section class="card pad">
    <div class="seg" role="tablist" aria-label="Entry type">
      <a href="?type=fuel" class="{% if entry_type == 'fuel' %}on{% endif %}">{% bi "تفويلة وقود" "Fuel fill" %}</a>
      <a href="?type=odo" class="{% if entry_type == 'odo' %}on{% endif %}">{% bi "قراءة عداد" "Odometer reading" %}</a>
      <a href="?type=exp" class="{% if entry_type == 'exp' %}on{% endif %}">{% bi "مصروف" "Expense" %}</a>
    </div>

    <form method="post" enctype="multipart/form-data" novalidate>
      {% csrf_token %}
      <input type="hidden" name="entry_type" value="{{ entry_type }}">

      <div class="fg">
        {% for field in form %}
        <div class="fl {% if field.name == 'note' or field.name == 'attachment' %}full{% endif %}">
          <label for="{{ field.id_for_label }}">{{ field.label }}</label>
          {{ field }}
          {% if field.errors %}
            <small style="color: var(--red);">{{ field.errors.0 }}</small>
          {% endif %}
        </div>
        {% endfor %}
      </div>

      <div class="acts">
        <button type="submit" class="btn pri">{% bi "حفظ كمسودة" "Save as draft" %}</button>
        <a href="?type={{ entry_type }}" class="btn">{% bi "مسح الحقول" "Clear fields" %}</a>
      </div>
    </form>
  </section>

  <section class="card pad">
    <h2 style="margin-bottom: 8px;">{% bi "فحوصات قبل الحفظ" "Checks before saving" %}</h2>
    <div id="chk">
      <div class="chk"><i class="y">✓</i><span>{% bi "العداد لا يقل عن آخر قراءة معتمدة للشاحنة" "Odometer not below last approved reading" %}</span></div>
      <div class="chk"><i class="y">✓</i><span>{% bi "كمية الوقود ضمن سعة خزان الشاحنة" "Fuel within truck tank capacity" %}</span></div>
      <div class="chk"><i class="z">•</i><span>{% bi "المرفق اختياري عند التسجيل ويُراجع قبل الاعتماد" "Attachment optional on entry, checked before approval" %}</span></div>
      <div class="chk"><i class="y">✓</i><span>{% bi "صلاحيتك الحالية" "Current role" %}: {{ user.get_role_display }}</span></div>
    </div>
  </section>
</div>
{% endblock %}
```

---
## `templates/fleet/fleet_list.html`

**الشرح:** واجهة الشاحنات والسائقين: جدول وبحث وفلترة + نماذج إضافة شاحنة وسائق.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "الشاحنات — مركز تحكم الأسطول" "Trucks — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "الشاحنات والسائقون" "Trucks & Drivers" %}{% endblock %}
{% block page_subtitle %}{% bi "إدارة أسطول" "Manage fleet for" %} {{ request.tenant.name }}{% endblock %}
{% block export_button %}<a href="{% url 'fleet:export' %}" class="btn pri">⬇ {% bi "تصدير Excel" "Export Excel" %}</a>{% endblock %}

{% block content %}
<div class="cols2">
  <section class="card" style="padding-bottom: 6px;">
    <form method="get" class="tools">
      <input type="search" name="q" value="{{ q }}" placeholder="{% bi 'ابحث بالكود أو اللوحة أو السائق' 'Search by code, plate or driver' %}" aria-label="Search">
      <select name="status" onchange="this.form.submit()">
        <option value="all" {% if status_filter == 'all' %}selected{% endif %}>{% bi "كل الحالات" "All statuses" %}</option>
        <option value="ok" {% if status_filter == 'ok' %}selected{% endif %}>{% bi "نشطة" "Active" %}</option>
        <option value="warn" {% if status_filter == 'warn' %}selected{% endif %}>{% bi "تحتاج متابعة" "Needs follow-up" %}</option>
        <option value="bad" {% if status_filter == 'bad' %}selected{% endif %}>{% bi "تحتاج تدخلًا" "Needs action" %}</option>
      </select>
      <button type="submit" class="btn pri">{% bi "بحث" "Search" %}</button>
    </form>

    <div class="tw">
      <table>
        <thead>
          <tr>
            <th>{% bi "الشاحنة" "Truck" %}</th>
            <th>{% bi "السائق" "Driver" %}</th>
            <th>{% bi "العداد (كم)" "Odometer (km)" %}</th>
            <th>{% bi "كم/لتر (المعتاد)" "km/L (usual)" %}</th>
            <th>{% bi "الصيانة القادمة" "Next service" %}</th>
            <th>{% bi "الحالة" "Status" %}</th>
          </tr>
        </thead>
        <tbody>
          {% for truck in trucks %}
          <tr>
            <td>
              <b class="num">{{ truck.code }}</b><br>
              <span class="mut">{{ truck.plate_number }} · {{ truck.model_name }}</span>
            </td>
            <td>{{ truck.driver.name|default:"—" }}</td>
            <td class="num">{{ truck.current_odometer }}</td>
            <td class="num">{{ truck.usual_km_per_liter }}</td>
            <td class="num">{{ truck.next_service_odometer }}</td>
            <td>
              <span class="pill {{ truck.computed_status }}">
                {% if truck.computed_status == 'bad' %}{% bi "تحتاج تدخلًا" "Needs action" %}
                {% elif truck.computed_status == 'warn' %}{% bi "تحتاج متابعة" "Needs follow-up" %}
                {% else %}{% bi "نشطة" "Active" %}{% endif %}
              </span>
            </td>
          </tr>
          {% empty %}
          <tr>
            <td colspan="6" class="mut">{% bi "لا توجد شاحنات مسجلة بعد. أضف أول شاحنة من النموذج الجانبي." "No trucks yet. Add your first truck using the form." %}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <div style="display: grid; gap: 14px;">
    <section class="card pad">
      <h2 style="margin-bottom: 12px;">{% bi "إضافة شاحنة جديدة" "Add new truck" %}</h2>
      <form method="post" novalidate>
        {% csrf_token %}
        <input type="hidden" name="form_action" value="create_truck">
        <div class="fg">
          {% for field in truck_form %}
          <div class="fl {% if field.name == 'driver' or field.name == 'model_name' %}full{% endif %}">
            <label for="{{ field.id_for_label }}">{{ field.label }}</label>
            {{ field }}
            {% if field.errors %}<small style="color: var(--red);">{{ field.errors.0 }}</small>{% endif %}
          </div>
          {% endfor %}
        </div>
        <div class="acts">
          <button type="submit" class="btn pri">{% bi "حفظ الشاحنة" "Save truck" %}</button>
        </div>
      </form>
    </section>

    <section class="card pad">
      <h2 style="margin-bottom: 12px;">{% bi "إضافة سائق جديد" "Add new driver" %}</h2>
      <form method="post" novalidate>
        {% csrf_token %}
        <input type="hidden" name="form_action" value="create_driver">
        <div class="fg">
          {% for field in driver_form %}
          <div class="fl {% if field.name == 'name' %}full{% endif %}">
            <label for="{{ field.id_for_label }}">{{ field.label }}</label>
            {{ field }}
            {% if field.errors %}<small style="color: var(--red);">{{ field.errors.0 }}</small>{% endif %}
          </div>
          {% endfor %}
        </div>
        <div class="acts">
          <button type="submit" class="btn pri">{% bi "حفظ السائق" "Save driver" %}</button>
        </div>
      </form>
    </section>
  </div>
</div>
{% endblock %}
```

---
## `templates/operations/review_list.html`

**الشرح:** واجهة المراجعة والاعتماد: فلترة الحركات وأزرار الاعتماد والرفض.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "المراجعة والاعتماد — مركز تحكم الأسطول" "Review & Approval — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "المراجعة والاعتماد" "Review & approval" %}{% endblock %}
{% block page_subtitle %}{% bi "راجع الحركات والمستندات قبل اعتمادها أو عكسها" "Check entries and documents before approving or reversing" %} — {{ request.tenant.name }}{% endblock %}
{% block export_button %}<a href="{% url 'operations:review_export' %}" class="btn pri">⬇ {% bi "تصدير Excel" "Export Excel" %}</a>{% endblock %}

{% block content %}
<section class="card" style="padding-bottom: 6px;">
  <form method="get" class="tools">
    <select name="status" onchange="this.form.submit()">
      <option value="all" {% if status_filter == 'all' %}selected{% endif %}>{% bi "كل الحركات" "All entries" %}</option>
      <option value="draft" {% if status_filter == 'draft' %}selected{% endif %}>{% bi "بانتظار المراجعة" "Pending only" %}</option>
      <option value="done" {% if status_filter == 'done' %}selected{% endif %}>{% bi "تمت مراجعتها" "Reviewed" %}</option>
    </select>
  </form>

  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>{% bi "الرقم" "ID" %}</th>
          <th>{% bi "الشاحنة" "Truck" %}</th>
          <th>{% bi "النوع" "Type" %}</th>
          <th>{% bi "التاريخ" "Date" %}</th>
          <th>{% bi "القيمة" "Value" %}</th>
          <th>{% bi "المستند" "Document" %}</th>
          <th>{% bi "الحالة" "Status" %}</th>
          <th>{% bi "الإجراء" "Action" %}</th>
        </tr>
      </thead>
      <tbody>
        {% for e in entries %}
        <tr>
          <td class="num">#{{ e.id }}</td>
          <td><b class="num">{{ e.truck.code }}</b></td>
          <td>{{ e.type_label }}</td>
          <td class="num">{{ e.date|date:"Y-m-d" }}</td>
          <td>{{ e.value_label }}</td>
          <td>
            {% if e.has_doc %}
              <span class="pill ok">{% bi "مرفق" "Attached" %}</span>
            {% else %}
              <span class="pill warn">{% bi "بدون مرفق" "Missing" %}</span>
            {% endif %}
          </td>
          <td>
            <span class="pill {% if e.status == 'draft' %}warn{% elif e.status == 'approved' %}ok{% else %}bad{% endif %}">
              {{ e.status_label }}
            </span>
          </td>
          <td>
            {% if e.status == 'draft' %}
              <form method="post" style="display: inline-flex; gap: 6px; align-items: center;">
                {% csrf_token %}
                <input type="hidden" name="entry_type" value="{{ e.type_key }}">
                <input type="hidden" name="entry_id" value="{{ e.id }}">
                <button type="submit" name="action" value="approve" class="btn pri">{% bi "اعتماد" "Approve" %}</button>
                <button type="submit" name="action" value="reverse" class="btn dng">{% bi "رفض" "Reject" %}</button>
              </form>
            {% else %}
              —
            {% endif %}
          </td>
        </tr>
        {% empty %}
        <tr>
          <td colspan="8" class="mut">{% bi "لا توجد حركات مسجلة حتى الآن." "No entries logged yet." %}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</section>
{% endblock %}
```

---
## `templates/maintenance/maintenance_list.html`

**الشرح:** واجهة الصيانة الدورية: مؤشرات الحالة، جدول الشاحنات، ونموذج تسجيل الصيانة.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "الصيانة — مركز تحكم الأسطول" "Maintenance — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "الصيانة الدورية" "Maintenance" %}{% endblock %}
{% block page_subtitle %}{% bi "مواعيد الصيانة حسب قراءة العداد وتسجيل الصيانات المنفذة" "Service due dates based on odometer & service logging" %} — {{ request.tenant.name }}{% endblock %}
{% block export_button %}<a href="{% url 'maintenance:export' %}" class="btn pri">⬇ {% bi "تصدير Excel" "Export Excel" %}</a>{% endblock %}

{% block content %}
<div class="kpis">
  <div class="card kpi r">
    <span>{% bi "متأخرة" "Overdue" %}</span>
    <strong class="num">{{ overdue_count }}</strong>
    <em>{% bi "تجاوزت الموعد" "past due" %}</em>
  </div>
  <div class="card kpi a">
    <span>{% bi "قريبة (أقل من 1,500 كم)" "Due soon (under 1,500 km)" %}</span>
    <strong class="num">{{ near_count }}</strong>
    <em>{% bi "تحتاج جدولة" "needs scheduling" %}</em>
  </div>
  <div class="card kpi g">
    <span>{% bi "ضمن الجدول" "On schedule" %}</span>
    <strong class="num">{{ ok_count }}</strong>
    <em>{% bi "حالة طبيعية" "normal" %}</em>
  </div>
  <div class="card kpi">
    <span>{% bi "سجلات الصيانة" "Service records" %}</span>
    <strong class="num">{{ recent_records|length }}</strong>
    <em>{% bi "أحدث السجلات" "recent logs" %}</em>
  </div>
</div>

<div class="cols2">
  <section class="card" style="padding-bottom: 6px;">
    <div class="h">
      <h2>{% bi "جدول صيانة الشاحنات" "Truck service schedule" %}</h2>
      <small>{% bi "مرتبة حسب المتبقي من الكيلومترات" "Sorted by remaining km" %}</small>
    </div>
    <div class="tw">
      <table>
        <thead>
          <tr>
            <th>{% bi "الشاحنة" "Truck" %}</th>
            <th>{% bi "السائق" "Driver" %}</th>
            <th>{% bi "العداد الحالي" "Current odometer" %}</th>
            <th>{% bi "العداد عند الموعد" "Odometer at due" %}</th>
            <th>{% bi "المتبقي (كم)" "Remaining (km)" %}</th>
            <th>{% bi "الحالة" "Status" %}</th>
          </tr>
        </thead>
        <tbody>
          {% for truck in trucks %}
          <tr>
            <td><b class="num">{{ truck.code }}</b></td>
            <td>{{ truck.driver.name|default:"—" }}</td>
            <td class="num">{{ truck.current_odometer }}</td>
            <td class="num">{{ truck.next_service_odometer }}</td>
            <td class="num">{{ truck.remaining_service_km }}</td>
            <td>
              <span class="pill {% if truck.remaining_service_km < 0 %}bad{% elif truck.remaining_service_km < 1500 %}warn{% else %}ok{% endif %}">
                {% if truck.remaining_service_km < 0 %}{% bi "متأخرة" "Overdue" %}
                {% elif truck.remaining_service_km < 1500 %}{% bi "قريبة" "Due soon" %}
                {% else %}{% bi "ضمن الجدول" "On schedule" %}{% endif %}
              </span>
            </td>
          </tr>
          {% empty %}
          <tr>
            <td colspan="6" class="mut">{% bi "لا توجد شاحنات مسجلة بعد." "No trucks registered yet." %}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card pad">
    <h2 style="margin-bottom: 12px;">{% bi "تسجيل صيانة منفذة" "Log service" %}</h2>
    <form method="post" novalidate>
      {% csrf_token %}
      <div class="fg">
        {% for field in form %}
        <div class="fl {% if field.name == 'note' or field.name == 'truck' %}full{% endif %}">
          <label for="{{ field.id_for_label }}">{{ field.label }}</label>
          {{ field }}
          {% if field.errors %}<small style="color: var(--red);">{{ field.errors.0 }}</small>{% endif %}
        </div>
        {% endfor %}
      </div>
      <div class="acts">
        <button type="submit" class="btn pri">{% bi "حفظ الصيانة" "Save service" %}</button>
      </div>
    </form>
  </section>
</div>
{% endblock %}
```

---
## `templates/audit/audit_log_list.html`

**الشرح:** واجهة سجل التدقيق للمالك: عرض الإجراءات المسجلة بشكل معزول.

```html
{% extends "base.html" %}
{% load ui_i18n %}

{% block title %}{% bi "سجل التدقيق — مركز تحكم الأسطول" "Audit Log — Fleet Control Center" %}{% endblock %}
{% block page_title %}{% bi "سجل التدقيق" "Audit Log" %}{% endblock %}
{% block page_subtitle %}{% bi "سجل غير قابل للتعديل أو الحذف لجميع الإجراءات الحساسة" "Immutable trail of all sensitive actions" %} — {{ request.tenant.name }}{% endblock %}
{% block export_button %}<a href="{% url 'audit:export' %}" class="btn pri">⬇ {% bi "تصدير Excel" "Export Excel" %}</a>{% endblock %}

{% block content %}
<section class="card" style="padding-bottom: 6px;">
  <div class="h">
    <h2>{% bi "أحدث الإجراءات المسجلة" "Latest recorded actions" %}</h2>
    <small>{% bi "معزول بالكامل على مستوى الشركة" "Strictly tenant-isolated for" %} ({{ request.tenant.name }})</small>
  </div>
  <div class="tw">
    <table>
      <thead>
        <tr>
          <th>{% bi "التاريخ والوقت" "Timestamp" %}</th>
          <th>{% bi "المستخدم" "Actor" %}</th>
          <th>{% bi "الإجراء" "Action" %}</th>
          <th>{% bi "الكيان" "Entity" %}</th>
          <th>{% bi "السبب" "Reason" %}</th>
        </tr>
      </thead>
      <tbody>
        {% for log in logs %}
        <tr>
          <td class="num">{{ log.created_at|date:"Y-m-d H:i" }}</td>
          <td>{{ log.actor.display_name|default:"System" }}</td>
          <td><span class="pill ok">{{ log.action }}</span></td>
          <td>{{ log.entity_type }} <span class="num">#{{ log.entity_id }}</span></td>
          <td>{{ log.reason|default:"—" }}</td>
        </tr>
        {% empty %}
        <tr>
          <td colspan="5" class="mut">{% bi "لا توجد سجلات تدقيق حتى الآن." "No audit entries yet." %}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</section>
{% endblock %}
```

---
## `tests/__init__.py`

**الشرح:** حزمة الاختبارات الآلية.

```python
"""Test suite for Slice 1: Tenant Isolation, RBAC, and AuditLog Immutability."""
```

---
## `tests/conftest.py`

**الشرح:** تجهيزات `pytest` المشتركة: شركتان (`company_a`, `company_b`) ومستخدمون للأدوار الثلاثة في كل شركة.

```python
"""Shared pytest fixtures for multi-tenant and RBAC tests."""

import pytest

from apps.accounts.models import User, UserRole
from apps.accounts.services import create_tenant_user
from apps.tenants.models import Company
from apps.tenants.services import create_company


@pytest.fixture
def company_a(db: None) -> Company:
    return create_company(name="شركة النقل الأولى", slug="company-a")


@pytest.fixture
def company_b(db: None) -> Company:
    return create_company(name="شركة النقل الثانية", slug="company-b")


@pytest.fixture
def owner_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="owner_a",
        password="TestPassword123!",
        role=UserRole.OWNER,
        full_name_ar="مالك الشركة الأولى",
    )


@pytest.fixture
def reviewer_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="reviewer_a",
        password="TestPassword123!",
        role=UserRole.REVIEWER,
        full_name_ar="مراجع الشركة الأولى",
    )


@pytest.fixture
def data_entry_a(company_a: Company) -> User:
    return create_tenant_user(
        company=company_a,
        username="entry_a",
        password="TestPassword123!",
        role=UserRole.DATA_ENTRY,
        full_name_ar="مدخل بيانات الأولى",
    )


@pytest.fixture
def owner_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="owner_b",
        password="TestPassword123!",
        role=UserRole.OWNER,
        full_name_ar="مالك الشركة الثانية",
    )


@pytest.fixture
def reviewer_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="reviewer_b",
        password="TestPassword123!",
        role=UserRole.REVIEWER,
        full_name_ar="مراجع الشركة الثانية",
    )


@pytest.fixture
def data_entry_b(company_b: Company) -> User:
    return create_tenant_user(
        company=company_b,
        username="entry_b",
        password="TestPassword123!",
        role=UserRole.DATA_ENTRY,
        full_name_ar="مدخل بيانات الثانية",
    )
```

---
## `tests/test_tenant_isolation.py`

**الشرح:** اختبارات العزل الإلزامية بين المستأجرين على مستوى ORM وHTTP وطبقة الخدمات.

```python
"""Mandatory automated cross-tenant isolation tests (ORM, HTTP, and Service layers)."""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import log_action
from apps.tenants.context import tenant_context
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_queryset_fail_closed_without_tenant_context(company_a: Company, owner_a: User) -> None:
    log_action(
        company=company_a,
        actor=owner_a,
        action="test.event",
        entity_type="Test",
        entity_id="1",
    )
    assert AuditLog.objects.count() == 0
    assert AuditLog.unscoped_objects.count() >= 1


@pytest.mark.django_db
def test_orm_queryset_scoped_to_active_tenant(
    company_a: Company, company_b: Company, owner_a: User, owner_b: User
) -> None:
    log_a = log_action(
        company=company_a,
        actor=owner_a,
        action="tenant_a.secret_event",
        entity_type="Truck",
        entity_id="A-100",
        reason="بيانات خاصة بالشركة الأولى",
    )
    log_b = log_action(
        company=company_b,
        actor=owner_b,
        action="tenant_b.secret_event",
        entity_type="Truck",
        entity_id="B-200",
        reason="بيانات خاصة بالشركة الثانية",
    )

    with tenant_context(company_a):
        visible_ids = list(AuditLog.objects.values_list("id", flat=True))
        assert log_a.id in visible_ids
        assert log_b.id not in visible_ids

        with pytest.raises(PermissionDenied):
            AuditLog.objects.for_tenant(company_b)


@pytest.mark.django_db
def test_http_audit_view_isolates_tenants(
    client: Client,
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    log_action(
        company=company_a,
        actor=owner_a,
        action="tenant_a.only",
        entity_type="Company",
        entity_id="A-999",
        reason="سبب خاص بالأولى",
    )
    log_action(
        company=company_b,
        actor=owner_b,
        action="tenant_b.only",
        entity_type="Company",
        entity_id="B-999",
        reason="سبب سري للشركة الثانية",
    )

    client.force_login(owner_a)
    response = client.get(reverse("audit:list"))

    assert response.status_code == 200
    body = response.content.decode("utf-8")
    assert "tenant_a.only" in body
    assert "سبب خاص بالأولى" in body
    assert "tenant_b.only" not in body
    assert "سبب سري للشركة الثانية" not in body


@pytest.mark.django_db
def test_service_layer_blocks_cross_tenant_mutations(
    company_a: Company, company_b: Company, owner_a: User
) -> None:
    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_b,
            actor=owner_a,
            settings_patch={"fuel_variance_pct": 25},
        )

    with pytest.raises(ValueError):
        log_action(
            company=company_b,
            actor=owner_a,
            action="cross_tenant.attempt",
            entity_type="Company",
            entity_id=str(company_b.pk),
        )
```

---
## `tests/test_rbac.py`

**الشرح:** اختبارات حدود الصلاحيات (`data_entry`, `reviewer`, `owner`) وتبديل اللغة العربية/الإنجليزية.

```python
"""RBAC permission boundary tests across data_entry, reviewer, and owner."""

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.accounts.services import create_tenant_user
from apps.core.permissions import assert_user_role
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_unauthenticated_redirects_to_login(client: Client) -> None:
    for url_name in (
        "core:dashboard",
        "core:operations_home",
        "core:management_home",
        "audit:list",
    ):
        response = client.get(reverse(url_name))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_health_check_public(client: Client) -> None:
    response = client.get(reverse("core:health"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_data_entry_rbac_boundaries(client: Client, company_a: Company, data_entry_a: User) -> None:
    client.force_login(data_entry_a)

    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("core:management_home")).status_code == 403
    assert client.get(reverse("audit:list")).status_code == 403

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:operations_home")

    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_a,
            actor=data_entry_a,
            settings_patch={"fuel_variance_pct": 20},
        )

    with pytest.raises(PermissionDenied):
        create_tenant_user(
            company=company_a,
            actor=data_entry_a,
            username="unauth_user",
            password="TestPassword123!",
            role=UserRole.DATA_ENTRY,
        )


@pytest.mark.django_db
def test_reviewer_rbac_boundaries(client: Client, company_a: Company, reviewer_a: User) -> None:
    client.force_login(reviewer_a)

    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("core:management_home")).status_code == 403
    assert client.get(reverse("audit:list")).status_code == 403

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:operations_home")

    with pytest.raises(PermissionDenied):
        update_company_settings(
            company=company_a,
            actor=reviewer_a,
            settings_patch={"fuel_variance_pct": 20},
        )


@pytest.mark.django_db
def test_owner_rbac_full_access_and_rtl_layout(
    client: Client, company_a: Company, owner_a: User
) -> None:
    client.force_login(owner_a)

    ops_resp = client.get(reverse("core:operations_home"))
    mgmt_resp = client.get(reverse("core:management_home"))
    audit_resp = client.get(reverse("audit:list"))

    assert ops_resp.status_code == 200
    assert mgmt_resp.status_code == 200
    assert audit_resp.status_code == 200

    dash_resp = client.get(reverse("core:dashboard"))
    assert dash_resp.status_code == 302
    assert dash_resp.url == reverse("core:management_home")

    html = mgmt_resp.content.decode("utf-8")
    assert '<html lang="ar" dir="rtl">' in html
    assert company_a.name in html


@pytest.mark.django_db
def test_assert_user_role_cross_tenant_guard(company_b: Company, owner_a: User) -> None:
    with pytest.raises(PermissionDenied):
        assert_user_role(owner_a, [UserRole.OWNER], company=company_b)


@pytest.mark.django_db
def test_language_toggle_switches_between_ar_and_en(client: Client, owner_a: User) -> None:
    client.force_login(owner_a)

    # Default is Arabic RTL
    resp_ar = client.get(reverse("core:management_home"))
    assert '<html lang="ar" dir="rtl">' in resp_ar.content.decode("utf-8")

    # Toggle to English LTR
    toggle_resp = client.post(
        reverse("core:toggle_language"),
        {"next": reverse("core:management_home")},
        follow=True,
    )
    html_en = toggle_resp.content.decode("utf-8")
    assert '<html lang="en" dir="ltr">' in html_en
    assert "Overview" in html_en

    # Toggle back to Arabic RTL
    toggle_back = client.post(
        reverse("core:toggle_language"),
        {"next": reverse("core:management_home")},
        follow=True,
    )
    assert '<html lang="ar" dir="rtl">' in toggle_back.content.decode("utf-8")
```

---
## `tests/test_audit_immutability.py`

**الشرح:** اختبارات عدم قابلية تعديل أو حذف `AuditLog` وتسجيل التغييرات تلقائياً.

```python
"""Tests proving AuditLog immutability and automatic service-layer audit trails."""

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import log_action
from apps.tenants.context import tenant_context
from apps.tenants.models import Company
from apps.tenants.services import update_company_settings


@pytest.mark.django_db
def test_audit_log_cannot_be_updated_or_deleted(company_a: Company, owner_a: User) -> None:
    entry = log_action(
        company=company_a,
        actor=owner_a,
        action="test.immutable",
        entity_type="Truck",
        entity_id="42",
        reason="اختبار عدم قابلية التعديل",
    )

    entry.reason = "محاولة تزوير"
    with pytest.raises(ValidationError):
        entry.save()

    with pytest.raises(ValidationError):
        entry.delete()

    with tenant_context(company_a):
        with pytest.raises(ValidationError):
            AuditLog.objects.filter(pk=entry.pk).update(reason="محاولة تعديل جماعي")

        with pytest.raises(ValidationError):
            AuditLog.objects.filter(pk=entry.pk).delete()


@pytest.mark.django_db
def test_update_company_settings_records_audit_log(company_a: Company, owner_a: User) -> None:
    updated = update_company_settings(
        company=company_a,
        actor=owner_a,
        settings_patch={"fuel_variance_pct": 12},
        reason="معايرة مبدئية لاستهلاك الوقود",
    )
    assert updated.get_setting("fuel_variance_pct") == 12

    with tenant_context(company_a):
        audit = AuditLog.objects.filter(
            action="company.settings_updated",
            entity_id=str(company_a.pk),
        ).first()
        assert audit is not None
        assert audit.actor_id == owner_a.pk
        assert audit.old_values["fuel_variance_pct"] == 15
        assert audit.new_values["fuel_variance_pct"] == 12
        assert audit.reason == "معايرة مبدئية لاستهلاك الوقود"
```

---
## `tests/test_fleet_operations.py`

**الشرح:** اختبارات عزل الأسطول والحركات، ومنع `data_entry` من الاعتماد، ومنع الحذف، وتحديث موعد الصيانة.

```python
"""Tests for Fleet, Operations, Maintenance: Tenant Isolation, RBAC, and Append-Only."""

from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.fleet.models import Truck
from apps.fleet.services import create_truck
from apps.maintenance.services import log_maintenance_service
from apps.operations.models import FuelRecord
from apps.operations.services import approve_entry, create_fuel_record, reverse_entry
from apps.tenants.context import tenant_context
from apps.tenants.models import Company


@pytest.mark.django_db
def test_fleet_and_operations_tenant_isolation(
    client: Client,
    company_a: Company,
    company_b: Company,
    data_entry_a: User,
    owner_b: User,
) -> None:
    truck_a = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-A1",
        plate_number="أ ب ج 111",
        model_name="Mercedes Actros",
        current_odometer=10000,
    )
    truck_b = create_truck(
        company=company_b,
        actor=owner_b,
        code="TR-B1",
        plate_number="د هـ و 222",
        model_name="Volvo FH",
        current_odometer=20000,
    )

    with tenant_context(company_a):
        codes = list(Truck.objects.values_list("code", flat=True))
        assert codes == ["TR-A1"]

    client.force_login(data_entry_a)
    resp = client.get(reverse("fleet:list"))
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")
    assert "TR-A1" in html
    assert "TR-B1" not in html

    with pytest.raises(ValueError):
        create_fuel_record(
            company=company_a,
            actor=data_entry_a,
            truck=truck_b,
            fill_date=date(2026, 12, 10),
            odometer_km=20500,
            liters=Decimal("200"),
            amount=Decimal("5000"),
        )
    assert truck_a.code == "TR-A1"


@pytest.mark.django_db
def test_data_entry_cannot_review_or_approve(
    client: Client,
    company_a: Company,
    data_entry_a: User,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-101",
        plate_number="س ط ن 4821",
        model_name="Mercedes Actros",
        current_odometer=50000,
        next_service_odometer=60000,
    )
    fuel = create_fuel_record(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        fill_date=date(2026, 12, 10),
        odometer_km=50500,
        liters=Decimal("300"),
        amount=Decimal("9000"),
    )

    client.force_login(data_entry_a)
    assert client.get(reverse("fleet:list")).status_code == 200
    assert client.get(reverse("core:operations_home")).status_code == 200
    assert client.get(reverse("maintenance:list")).status_code == 200
    assert client.get(reverse("operations:review")).status_code == 403

    with pytest.raises(PermissionDenied):
        approve_entry(
            company=company_a,
            actor=data_entry_a,
            entry_type="fuel",
            entry_id=fuel.pk,
        )

    # Owner approves and truck odometer advances
    approved = approve_entry(
        company=company_a,
        actor=owner_a,
        entry_type="fuel",
        entry_id=fuel.pk,
    )
    assert approved.status == "approved"
    truck.refresh_from_db()
    assert truck.current_odometer == 50500


@pytest.mark.django_db
def test_append_only_events_cannot_be_deleted_and_maintenance_updates_due(
    company_a: Company,
    data_entry_a: User,
    owner_a: User,
) -> None:
    truck = create_truck(
        company=company_a,
        actor=data_entry_a,
        code="TR-202",
        plate_number="ق ب ر 9104",
        model_name="Volvo FH 460",
        current_odometer=100000,
        next_service_odometer=100500,
    )
    fuel = create_fuel_record(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        fill_date=date(2026, 12, 10),
        odometer_km=100200,
        liters=Decimal("250"),
        amount=Decimal("7500"),
    )

    with pytest.raises(ValidationError):
        fuel.delete()

    with pytest.raises(FuelRecord.DoesNotExist):
        with tenant_context(company_a):
            reverse_entry(
                company=company_a,
                actor=owner_a,
                entry_type="fuel",
                entry_id=999999,
                reason="اختبار",
            )

    rec = log_maintenance_service(
        company=company_a,
        actor=data_entry_a,
        truck=truck,
        service_date=date(2026, 12, 10),
        odometer_km=100300,
        service_type="تغيير زيت وفلاتر",
        cost_amount=Decimal("4500"),
    )
    truck.refresh_from_db()
    assert truck.next_service_odometer == 110300
    assert rec.next_due_odometer == 110300
```

---
## `tests/test_exports.py`

**الشرح:** اختبارات عزل ملفات Excel المصدّرة بين الشركات، صلاحيات التصدير، ومنع حقن الصيغ.

```python
"""Tenant isolation, RBAC, and safety tests for Excel (.xlsx) exports."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from django.test import Client
from django.urls import reverse
from openpyxl import load_workbook

from apps.accounts.models import User
from apps.core.exports import _sanitize_cell
from apps.fleet.services import create_truck
from apps.operations.services import create_fuel_record
from apps.tenants.models import Company


@pytest.mark.django_db
def test_excel_exports_isolate_tenants(
    client: Client,
    company_a: Company,
    company_b: Company,
    owner_a: User,
    owner_b: User,
) -> None:
    truck_a = create_truck(
        company=company_a,
        actor=owner_a,
        code="TR-EXP-A",
        plate_number="أ أ 111",
        model_name="Mercedes",
        current_odometer=1000,
    )
    truck_b = create_truck(
        company=company_b,
        actor=owner_b,
        code="TR-EXP-B",
        plate_number="ب ب 222",
        model_name="Volvo",
        current_odometer=2000,
    )
    create_fuel_record(
        company=company_a,
        actor=owner_a,
        truck=truck_a,
        fill_date=date(2026, 12, 10),
        odometer_km=1200,
        liters=Decimal("100"),
        amount=Decimal("3000"),
    )
    create_fuel_record(
        company=company_b,
        actor=owner_b,
        truck=truck_b,
        fill_date=date(2026, 12, 10),
        odometer_km=2200,
        liters=Decimal("150"),
        amount=Decimal("4500"),
    )

    client.force_login(owner_a)
    for url_name in ("fleet:export", "operations:review_export", "core:management_export"):
        resp = client.get(reverse(url_name))
        assert resp.status_code == 200
        assert (
            resp["Content-Type"]
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        wb = load_workbook(BytesIO(resp.content))
        ws = wb.active
        all_values = [str(cell.value) for row in ws.iter_rows() for cell in row if cell.value]
        assert "TR-EXP-A" in all_values
        assert "TR-EXP-B" not in all_values


@pytest.mark.django_db
def test_excel_exports_enforce_rbac(client: Client, data_entry_a: User, owner_a: User) -> None:
    client.force_login(data_entry_a)
    assert client.get(reverse("fleet:export")).status_code == 200
    assert client.get(reverse("maintenance:export")).status_code == 200
    assert client.get(reverse("operations:review_export")).status_code == 403
    assert client.get(reverse("audit:export")).status_code == 403
    assert client.get(reverse("core:management_export")).status_code == 403

    client.force_login(owner_a)
    assert client.get(reverse("audit:export")).status_code == 200


def test_excel_formula_injection_sanitization() -> None:
    assert _sanitize_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert _sanitize_cell("+1+1") == "'+1+1"
    assert _sanitize_cell(12345) == 12345
```

---
