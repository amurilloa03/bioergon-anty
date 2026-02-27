import React, { useState, useEffect } from "react";
import "../styles/FormBuilder.css";

function FormBuilder() {
    const [formTitle, setFormTitle] = useState("Mi Formulario");
    const [formDescription, setFormDescription] = useState("");
    const [questions, setQuestions] = useState([]);
    const [selectedQuestionId, setSelectedQuestionId] = useState(null);
    const [formId, setFormId] = useState(null);
    const [isSaving, setIsSaving] = useState(false);
    const [saveMessage, setSaveMessage] = useState("");
    const [isPreview, setIsPreview] = useState(false);

    const questionTypes = [
        { type: 'short-text', label: 'Texto corto', emoji: '📝' },
        { type: 'long-text', label: 'Texto largo', emoji: '📄' },
        { type: 'multiple-choice', label: 'Opción múltiple', emoji: '⭕' },
        { type: 'checkbox', label: 'Casillas', emoji: '✅' },
        { type: 'dropdown', label: 'Dropdown', emoji: '⬇️' },
        { type: 'rating', label: 'Calificación', emoji: '⭐' },
        { type: 'date', label: 'Fecha', emoji: '📅' }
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
                            <button 
                                key={star} 
                                type="button" 
                                className="star-btn"
                            >
                                ⭐
                            </button>
                        ))}
                    </div>
                );
            case 'date':
                return <input type="date" className="preview-input" />;

            case 'hand-interaction':
            return (
                <div className="hand-embed-container" style={{ width: '100%', overflow: 'hidden' }}>
                    {/* Incrustamos la vista de Flask aquí */}
                    <iframe 
                        src="/mano" 
                        title="Mano Interactiva"
                        style={{ 
                            width: '100%', 
                            height: '600px', /* Ajusta esta altura según necesites */
                            border: '1px solid #eee',
                            borderRadius: '8px'
                        }}
                    />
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
        <div className="form-builder-wrapper">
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
                        <div className="preview-card">
                            <h2 className="preview-title">{formTitle}</h2>
                            {formDescription && <p className="preview-description">{formDescription}</p>}

                            {questions.length === 0 ? (
                                <p className="preview-empty">No hay preguntas en este formulario</p>
                            ) : (
                                <form className="preview-form" onSubmit={(e) => e.preventDefault()}>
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
                        {/* Sidebar izquierdo - Tipos de preguntas */}
                <aside className="fb-sidebar-left">
                    <h3>Tipos de Preguntas</h3>
                    <div className="fb-question-types">
                        {/* Botones existentes para añadir preguntas */}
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

                        {/* --- BOTÓN MANO INTERACTIVA (INTEGRADO) --- */}
        <div style={{ width: '100%', height: '1px', background: '#ccc', margin: '10px 0' }}></div>
        
        <button
            className="fb-type-btn"
            onClick={() => addQuestion('hand-interaction')} 
            title="Insertar mapa de mano"
        >
            <span className="fb-type-emoji">🖐️</span>
            <span className="fb-type-label">Insertar Mano</span>
        </button>
        {/* ----------------------------------------------- */}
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
                                                    disabled={index === questions.length - 1}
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
