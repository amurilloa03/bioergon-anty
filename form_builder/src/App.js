import React from "react";
import "./App.css";
import FormBuilder from "./components/FormBuilder";
import FormResponder from "./components/FormResponder";

function App() {
  // Detectar si estamos en modo responder o editar según la ruta
  const currentPath = window.location.pathname;
  const isResponder = currentPath.includes('/responder-formulario');

  return (
    <div className="app-container">
      {isResponder ? <FormResponder /> : <FormBuilder />}
    </div>
  );
}

export default App;
