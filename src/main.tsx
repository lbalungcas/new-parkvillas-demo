import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/manrope';
import './styles/base.css';
import './styles/stage.css';
import './styles/ui.css';
import './styles/room.css';
import './styles/phone.css';
import { AppView } from './App';

createRoot(document.getElementById('root')!).render(<StrictMode><AppView /></StrictMode>);
