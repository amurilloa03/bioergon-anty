import React, { useState, useEffect } from "react";
import "../styles/FormBuilder.css";
import SelectorEspalda from './SelectorEspalda';
import SelectorMano from './SelectorMano';

function FormBuilder() {


    const [formTitle, setFormTitle] = useState("Mi Formulario");
    const [formDescription, setFormDescription] = useState("");
    const [questions, setQuestions] = useState([]);
    const [selectedQuestionId, setSelectedQuestionId] = useState(null);
    const [formId, setFormId] = useState(null);
    const [isSaving, setIsSaving] = useState(false);
    const [saveMessage, setSaveMessage] = useState("");
    const [isPreview, setIsPreview] = useState(false);
    const [theme, setTheme] = useState("default");

    const themes = [
        { id: 'default', label: 'Estándar', color: '#667eea', bg: '#f0f2f5' },
        { id: 'dark', label: 'Oscuro Moderno', color: '#BB86FC', bg: '#121212' },
        { id: 'nature', label: 'Verde Natura', color: '#2d6a4f', bg: '#f1f8e9' },
        { id: 'purple', label: 'Púrpura Real', color: '#8e44ad', bg: '#f3e5f5' },
        { id: 'ocean', label: 'Azul Océano', color: '#0077b6', bg: '#e0f7fa' }
    ];


    // ==========================================
    // 1. AQUÍ ESTÁ EL PRIMER CAMBIO (Línea 21)
    // Hemos añadido la última línea del Mapa Muscular
    // ==========================================
    const questionTypes = [
        { type: 'short-text', label: 'Texto corto', emoji: '📝' },
        { type: 'long-text', label: 'Texto largo', emoji: '📄' },
        { type: 'multiple-choice', label: 'Opción múltiple', emoji: '⭕' },
        { type: 'checkbox', label: 'Casillas', emoji: '✅' },
        { type: 'dropdown', label: 'Dropdown', emoji: '⬇️' },
        { type: 'rating', label: 'Calificación', emoji: '⭐' },
        { type: 'date', label: 'Fecha', emoji: '📅' },
        { type: 'muscle-map', label: 'Mapa Muscular', emoji: '🖐️' },
        { type: 'hand-map', label: 'Mapa de Mano', emoji: '✋' } // <--- ¡NUEVO!
    ];

    // Cargar formulario existente si tiene ID
    useEffect(() => {
        const params = new URLSearchParams(window.location.search);
        const id = params.get('form_id');
        if (id) {
            setFormId(id);
            loadFormData(id);
        }
    }, []);

    const loadFormData = async (id) => {
        try {
            const response = await fetch(`/api/formularios/${id}`);
            if (response.ok) {
                const data = await response.json();
                setFormTitle(data.title || "Mi Formulario");
                setFormDescription(data.description || "");
                setTheme(data.theme || "default");
                const questionsWithIds = (data.questions || []).map((q, idx) => ({

                    ...q,
                    id: q.id || Date.now() + idx
                }));
                setQuestions(questionsWithIds);
            }
        } catch (error) {
            console.error("Error cargando formulario:", error);
        }
    };

    const addQuestion = (type) => {
        const newQuestion = {
            id: Date.now(),
            type,
            text: "",
            required: false,
            options: (type === "multiple-choice" || type === "checkbox" || type === "dropdown") ? ["Opción 1", "Opción 2"] : [],
            image: null
        };
        setQuestions([...questions, newQuestion]);
        setSelectedQuestionId(newQuestion.id);
    };

    const updateQuestion = (id, updatedData) => {
        setQuestions(questions.map(q => q.id === id ? { ...q, ...updatedData } : q));
    };

    const deleteQuestion = (id) => {
        setQuestions(questions.filter(q => q.id !== id));
        if (selectedQuestionId === id) {
            setSelectedQuestionId(null);
        }
    };

    const moveQuestionUp = (index) => {
        if (index > 0) {
            const newQuestions = [...questions];
            [newQuestions[index - 1], newQuestions[index]] = [newQuestions[index], newQuestions[index - 1]];
            setQuestions(newQuestions);
        }
    };

    const moveQuestionDown = (index) => {
        if (index < questions.length - 1) {
            const newQuestions = [...questions];
            [newQuestions[index], newQuestions[index + 1]] = [newQuestions[index + 1], newQuestions[index]];
            setQuestions(newQuestions);
        }
    };

    const selectedQuestion = questions.find(q => q.id === selectedQuestionId);

    const renderQuestionInput = (question) => {
        switch (question.type) {
            case 'short-text':
                return <input type="text" className="preview-input" placeholder="Tu respuesta" />;
            case 'long-text':
                return <textarea className="preview-input" placeholder="Tu respuesta" rows="4" />;
            case 'multiple-choice':
                return (
                    <div className="preview-options">
                        {question.options.map((opt, idx) => (
                            <label key={idx} className="preview-option">
                                <input type="radio" name={`q-${question.id}`} value={opt} />
                                <span>{opt}</span>
                            </label>
                        ))}
                    </div>
                );
            case 'checkbox':
                return (
                    <div className="preview-options">
                        {question.options.map((opt, idx) => (
                            <label key={idx} className="preview-option">
                                <input type="checkbox" value={opt} />
                                <span>{opt}</span>
                            </label>
                        ))}
                    </div>
                );
            case 'dropdown':
                return (
                    <select className="preview-input">
                        <option value="">Selecciona una opción</option>
                        {question.options.map((opt, idx) => (
                            <option key={idx} value={opt}>{opt}</option>
                        ))}
                    </select>
                );
            case 'rating':
                return (
                    <div className="preview-rating">
                        {[1, 2, 3, 4, 5].map(star => (
                            <button key={star} className="star-btn">⭐</button>
                        ))}
                    </div>
                );
            case 'date':
                return <input type="date" className="preview-input" />;

            // ==========================================
            // 2. AQUÍ ESTÁ EL SEGUNDO CAMBIO (Línea 145)
            // Esto le dice al programa cómo dibujar el mapa en el editor
            // ==========================================
            case 'muscle-map':
                return (
                    <div className="preview-muscle-map" style={{
                        border: '2px dashed #ccc',
                        padding: '20px',
                        textAlign: 'center',
                        background: '#f9f9f9',
                        borderRadius: '8px',
                        color: '#666'
                    }}>
                        <div style={{ fontSize: '24px', marginBottom: '10px' }}>🖐️</div>
                        <strong>Mapa Corporal Interactivo</strong>
                        <p style={{ fontSize: '12px', margin: '5px 0 0' }}>
                            El usuario verá aquí el diagrama del cuerpo para seleccionar su dolor.
                        </p>
                    </div>
                );
            case 'hand-map':
                return (
                    <div className="preview-muscle-map" style={{
                        border: '2px dashed #ccc',
                        padding: '20px',
                        textAlign: 'center',
                        background: '#f9f9f9',
                        borderRadius: '8px',
                        color: '#666'
                    }}>
                        <div style={{ fontSize: '24px', marginBottom: '10px' }}>✋</div>
                        <strong>Mapa de Mano Interactivo</strong>
                        <p style={{ fontSize: '12px', margin: '5px 0 0' }}>
                            El usuario verá aquí el diagrama de la mano para seleccionar su dolor.
                        </p>
                    </div>
                );
            default:
                return null;
        }
    };

    const saveForm = async () => {
        setIsSaving(true);
        setSaveMessage("");
        try {
            const method = formId ? 'PUT' : 'POST';
            const url = formId ? `/api/formularios/${formId}` : '/api/formularios';

            const response = await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    title: formTitle,
                    description: formDescription,
                    theme: theme,
                    questions: questions
                })

            });

            if (response.ok) {
                const data = await response.json();
                if (!formId) {
                    setFormId(data.form_id);
                    window.history.replaceState({}, '', `/form-builder?form_id=${data.form_id}`);
                }
                setSaveMessage("✓ Formulario guardado correctamente");
                setTimeout(() => setSaveMessage(""), 3000);
            } else {
                setSaveMessage("✗ Error al guardar el formulario");
            }
        } catch (error) {
            console.error("Error guardando formulario:", error);
            setSaveMessage("✗ Error al guardar el formulario");
        } finally {
            setIsSaving(false);
        }
    };

    return (
        <div className={`form-builder-wrapper theme-${theme}`}>

            {/* Header */}
            <header className="fb-header">
                <div className="fb-header-content">
                    <h1>📋 Constructor de Formularios</h1>
                    <div className="fb-header-buttons">
                        <button className="fb-btn-save-header fb-btn-preview" onClick={() => setIsPreview(!isPreview)}>
                            {isPreview ? "✏️ Editar" : "👁️ Previsualizar"}
                        </button>
                        <button className="fb-btn-save-header" onClick={saveForm} disabled={isSaving || isPreview}>
                            {isSaving ? "Guardando..." : "💾 Guardar"}
                        </button>
                    </div>
                    {saveMessage && <div className="fb-save-message">{saveMessage}</div>}
                </div>
            </header>

            {/* Main Content */}
            <main className="fb-main">
                {isPreview ? (
                    // MODO PREVISUALIZACIÓN
                    <div className="fb-preview-container">
                        <div className={`preview-card theme-${theme}`}>

                            <h2 className="preview-title">{formTitle}</h2>
                            {formDescription && <p className="preview-description">{formDescription}</p>}

                            {questions.length === 0 ? (
                                <p className="preview-empty">No hay preguntas en este formulario</p>
                            ) : (
                                <form className="preview-form">
                                    {questions.map((question, index) => (
                                        <div key={question.id} className="preview-question">
                                            <label className="preview-question-label">
                                                <span className="preview-q-number">{index + 1}.</span>
                                                <span className="preview-q-text">{question.text || `Pregunta ${index + 1}`}</span>
                                                {question.required && <span className="preview-required">*</span>}
                                            </label>
                                            <div className="preview-input-wrapper">
                                                {renderQuestionInput(question)}
                                            </div>
                                        </div>
                                    ))}
                                    <button type="submit" className="preview-submit-btn">Enviar Respuestas</button>
                                </form>
                            )}
                        </div>
                    </div>
                ) : (
                    // MODO EDICIÓN
                    <div className="fb-container">
                        {/* Sidebar izquierdo - Tipos de preguntas */}
                        <aside className="fb-sidebar-left">
                            <h3>Tipos de Preguntas</h3>
                            <div className="fb-question-types">
                                {questionTypes.map(qt => (
                                    <button
                                        key={qt.type}
                                        className="fb-type-btn"
                                        onClick={() => addQuestion(qt.type)}
                                        title={qt.label}
                                    >
                                        <span className="fb-type-emoji">{qt.emoji}</span>
                                        <span className="fb-type-label">{qt.label}</span>
                                    </button>
                                ))}
                            </div>

                            <div className="fb-themes-section">
                                <h3>🎨 Temas</h3>
                                <div className="fb-themes-grid">
                                    {themes.map(t => (
                                        <button
                                            key={t.id}
                                            className={`fb-theme-btn ${theme === t.id ? 'active' : ''}`}
                                            onClick={() => setTheme(t.id)}
                                            style={{ '--theme-color': t.color, '--theme-bg': t.bg }}
                                        >
                                            <div className="fb-theme-preview">
                                                <div className="fb-theme-swatch" style={{ background: t.color }}></div>
                                            </div>
                                            <span>{t.label}</span>
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </aside>


                        {/* Centro - Preview de preguntas */}
                        <div className="fb-center">
                            <div className="fb-form-header">
                                <input
                                    type="text"
                                    value={formTitle}
                                    onChange={(e) => setFormTitle(e.target.value)}
                                    className="fb-title-input"
                                    placeholder="Título del formulario"
                                />
                                <textarea
                                    value={formDescription}
                                    onChange={(e) => setFormDescription(e.target.value)}
                                    className="fb-description-input"
                                    placeholder="Descripción (opcional)"
                                    rows="2"
                                />
                            </div>

                            {questions.length === 0 ? (
                                <div className="fb-empty-state">
                                    <p>📋 Añade preguntas para empezar a crear tu formulario</p>
                                </div>
                            ) : (
                                <div className="fb-questions-container">
                                    {questions.map((question, index) => (
                                        <div
                                            key={question.id}
                                            className={`fb-question-item ${selectedQuestionId === question.id ? 'selected' : ''}`}
                                            onClick={() => setSelectedQuestionId(question.id)}
                                        >
                                            <div className="fb-question-header">
                                                <span className="fb-question-number">{index + 1}</span>
                                                <span className="fb-question-type">{question.type}</span>
                                                {question.required && <span className="fb-required">*</span>}
                                            </div>
                                            <p className="fb-question-text">{question.text || `(sin texto)`}</p>
                                            {question.options && question.options.length > 0 && (
                                                <p className="fb-question-options">
                                                    {question.options.slice(0, 2).join(' • ')}
                                                    {question.options.length > 2 && ` +${question.options.length - 2}`}
                                                </p>
                                            )}
                                            {/* Renderizamos una mini-vista previa del input aquí también si es necesario */}
                                            {question.type === 'muscle-map' && (
                                                <div style={{ fontSize: '12px', color: '#888', fontStyle: 'italic', marginTop: '5px' }}>
                                                    [Mapa Corporal Interactivo]
                                                </div>
                                            )}

                                            <div className="fb-question-actions">
                                                <button
                                                    className="fb-move-btn fb-move-up-btn"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        moveQuestionUp(index);
                                                    }}
                                                    disabled={index === 0}
                                                    title="Mover arriba"
                                                >
                                                    ⬆️
                                                </button>
                                                <button
                                                    className="fb-move-btn fb-move-down-btn"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        moveQuestionDown(index);
                                                    }}
                                                    disabled={index < questions.length - 1 ? false : true}
                                                    title="Mover abajo"
                                                >
                                                    ⬇️
                                                </button>
                                                <button
                                                    className="fb-delete-btn"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        deleteQuestion(question.id);
                                                    }}
                                                    title="Eliminar pregunta"
                                                >
                                                    🗑️ Eliminar
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Sidebar derecho - Editor de pregunta seleccionada */}
                        <aside className="fb-sidebar-right">
                            {selectedQuestion ? (
                                <div className="fb-question-editor">
                                    <h3>✏️ Editar Pregunta</h3>
                                    <input
                                        type="text"
                                        value={selectedQuestion.text}
                                        onChange={(e) => updateQuestion(selectedQuestion.id, { text: e.target.value })}
                                        className="fb-input"
                                        placeholder="Texto de la pregunta"
                                    />

                                    <label className="fb-checkbox">
                                        <input
                                            type="checkbox"
                                            checked={selectedQuestion.required}
                                            onChange={(e) => updateQuestion(selectedQuestion.id, { required: e.target.checked })}
                                        />
                                        Pregunta requerida
                                    </label>

                                    {(selectedQuestion.type === "multiple-choice" || selectedQuestion.type === "checkbox" || selectedQuestion.type === "dropdown") && (
                                        <div className="fb-options-editor">
                                            <h4>Opciones</h4>
                                            {selectedQuestion.options.map((opt, idx) => (
                                                <div key={idx} className="fb-option-input-row">
                                                    <input
                                                        type="text"
                                                        value={opt}
                                                        onChange={(e) => {
                                                            const newOpts = [...selectedQuestion.options];
                                                            newOpts[idx] = e.target.value;
                                                            updateQuestion(selectedQuestion.id, { options: newOpts });
                                                        }}
                                                        className="fb-input"
                                                    />
                                                    <button
                                                        onClick={() => {
                                                            const newOpts = selectedQuestion.options.filter((_, i) => i !== idx);
                                                            updateQuestion(selectedQuestion.id, { options: newOpts });
                                                        }}
                                                        className="fb-remove-btn"
                                                    >
                                                        ✕
                                                    </button>
                                                </div>
                                            ))}
                                            <button
                                                onClick={() => updateQuestion(selectedQuestion.id, { options: [...selectedQuestion.options, "Nueva opción"] })}
                                                className="fb-add-option-btn"
                                            >
                                                + Añadir opción
                                            </button>
                                        </div>
                                    )}
                                </div>
                            ) : (
                                <div className="fb-no-selection">
                                    <p>👈 Selecciona una pregunta para editarla</p>
                                </div>
                            )}
                        </aside>
                    </div>
                )}
            </main>

            {/* Footer */}
            <footer className="fb-footer">
                <p>&copy; 2025 Constructor de Formularios</p>
            </footer>
        </div>
    );
}

export default FormBuilder;
