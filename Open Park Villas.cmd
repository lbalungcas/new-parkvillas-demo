@echo off
rem Opens the site on this computer: double-click this file. Close this window to stop it.
title Park Villas
cd /d "%~dp0"
where node >nul 2>nul || (echo Node.js is needed once: get it from nodejs.org, then open this file again. & pause & exit /b 1)
if not exist node_modules call npm install || (pause & exit /b 1)
rem (built anew whenever something was changed)
node studio\tools\fresh.mjs || call npm run build || (pause & exit /b 1)
call npm run preview -- --open
