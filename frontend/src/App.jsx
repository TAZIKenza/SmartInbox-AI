import React, { useCallback, useEffect, useState } from "react";
import {
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";

const api = async (path, options = {}) => {
  const response = await fetch(`/api${path}`, {
    credentials: "include",
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const rawBody = await response.text();
    let message = response.statusText;
    if (rawBody) {
      try {
        const body = JSON.parse(rawBody);
        message = body.detail || body.message || rawBody;
      } catch {
        message = rawBody;
      }
    }
    throw new Error(`HTTP ${response.status}: ${message}`);
  }

  if (response.status === 204) return null;
  return response.json();
};

function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await api(`/auth/${register ? "register" : "login"}`, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      await onLogin();
    } catch (err) {
      setError(`Vérifiez vos informations. ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth">
      <div className="auth-card">
        <div className="brand">✦ SmartInbox AI</div>
        <h1>{register ? "Créer un compte" : "Bienvenue"}</h1>
        <p>Votre boîte de réception, enfin intelligente.</p>

        <form onSubmit={submit}>
          <label htmlFor="email">E-mail</label>
          <input
            id="email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />

          <label htmlFor="password">Mot de passe</label>
          <input
            id="password"
            type="password"
            minLength="10"
            required
            autoComplete={register ? "new-password" : "current-password"}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />

          <button type="submit" disabled={submitting}>
            {submitting
              ? "Veuillez patienter…"
              : register
                ? "Créer mon compte"
                : "Se connecter"}
          </button>
        </form>

        {error && <p className="error">{error}</p>}

        <button
          type="button"
          className="linkbtn"
          onClick={() => {
            setRegister((value) => !value);
            setError("");
          }}
        >
          {register ? "Déjà inscrit ? Connexion" : "Créer un compte"}
        </button>
      </div>
    </div>
  );
}

function MessageList({ messages, emptyText = "Aucun message pour le moment." }) {
  if (!messages.length) return <div className="panel">{emptyText}</div>;

  return (
    <div className="messages">
      {messages.map((message) => (
        <Link
          className="message"
          to={`/message/${message.id}`}
          key={message.id}
        >
          <div className="avatar">
            {(message.sender || "?").trim().charAt(0).toUpperCase()}
          </div>
          <div className="message-body">
            <b>{message.sender || "Expéditeur inconnu"}</b>
            <span>{message.subject || message.content || "Sans contenu"}</span>
          </div>
          <small>
            {message.platform || "—"}
            {!message.is_read ? " · Non lu" : ""}
          </small>
        </Link>
      ))}
    </div>
  );
}

function Dashboard() {
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [demoLoading, setDemoLoading] = useState(false);
  const [notice, setNotice] = useState("");

  const loadMessages = useCallback(async () => {
    setError("");
    try {
      const result = await api("/messages?page=1&page_size=100");
      setMessages(result.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMessages();
  }, [loadMessages]);

  const loadDemo = async () => {
    setDemoLoading(true);
    setError("");
    setNotice("");
    try {
      const result = await api("/messages/demo", { method: "POST" });
      await loadMessages();
      setNotice(
        result?.created
          ? `${result.created} message(s) de démonstration ajouté(s).`
          : "Démonstration chargée."
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setDemoLoading(false);
    }
  };

  const unread = messages.filter((message) => !message.is_read).length;
  const simulatedGmail = messages.filter(
    (message) => message.platform === "gmail"
  ).length;

  return (
    <>
      <div className="top">
        <div>
          <span className="eyebrow">VOTRE ESPACE</span>
          <h1>Bonjour 👋</h1>
          <p>Voici ce qui se passe dans votre boîte de réception.</p>
        </div>
        <button type="button" onClick={loadDemo} disabled={demoLoading}>
          {demoLoading ? "Chargement…" : "Charger la démo"}
        </button>
      </div>

      <div className="stats">
        <div>
          <b>{messages.length}</b>
          <span>Messages</span>
        </div>
        <div>
          <b>{unread}</b>
          <span>Non lus</span>
        </div>
        <div>
          <b>{simulatedGmail}</b>
          <span>Gmail</span>
        </div>
      </div>

      {notice && <p>{notice}</p>}
      {error && <p className="error">{error}</p>}

      <div className="top">
        <h2>Messages récents</h2>
        <Link to="/inbox">Voir toute la boîte de réception →</Link>
      </div>

      {loading ? (
        <p className="loading">Chargement des messages…</p>
      ) : (
        <MessageList
          messages={messages.slice(0, 5)}
          emptyText="Votre boîte de réception est vide. Vous pouvez charger la démo."
        />
      )}
    </>
  );
}

function History() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/history")
      .then((data) =>
        setItems(data.sort((a, b) => b.created_at.localeCompare(a.created_at)))
      )
      .catch((err) => setError(err.message));
  }, []);

  return (
    <>
      <h1>Historique</h1>
      {error && <p className="error">{error}</p>}
      {!items && !error && <p>Chargement...</p>}
      {items?.length === 0 && <p>{"Aucune analyse pour le moment."}</p>}
      {items?.map((item) => (
        <div className="panel" key={`${item.message_id}-${item.version}`}>
          <p>
            <Link to={`/message/${item.message_id}`}>{item.sender}</Link>
            {" \u00b7 "}
            {new Date(item.created_at).toLocaleString("fr-FR")}
          </p>
          <small>
            Version {item.version} {"\u00b7"} {item.status} {"\u00b7"}{" "}
            {item.category || "-"} {"\u00b7 urgence : "}
            {item.urgency || "-"}
          </small>
        </div>
      ))}
    </>
  );
}

function Accounts() {
  const [accounts, setAccounts] = useState([]);
  const [notice, setNotice] = useState(
    new URLSearchParams(window.location.search).get("gmail") === "connected"
      ? "Compte Gmail connect\u00e9."
      : ""
  );
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api("/connectors").then(setAccounts).catch((err) => setNotice(err.message));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const act = async (request, message) => {
    setBusy(true);
    try {
      const result = await request();
      setNotice(message(result));
    } catch (err) {
      setNotice(err.message);
    }
    setBusy(false);
    load();
  };

  return (
    <>
      <h1>Comptes</h1>
      {notice && <p>{notice}</p>}
      <p>
        <a href="/api/connectors/gmail/start">Connecter un compte Gmail</a>
        {" (lecture seule)"}
      </p>
      {accounts.map((account) => (
        <div className="panel" key={account.id}>
          <p>
            <strong>Gmail</strong> {"\u00b7 "}
            {account.email}
          </p>
          <small>
            {account.status === "connected" ? "Connect\u00e9" : "\u00c0 reconnecter"}
            {account.last_synced_at
              ? ` \u00b7 derni\u00e8re synchronisation : ${new Date(account.last_synced_at).toLocaleString("fr-FR")}`
              : ""}
          </small>
          <p>
            <button
              disabled={busy}
              onClick={() =>
                act(
                  () => api(`/connectors/${account.id}/sync`, { method: "POST" }),
                  (r) => `${r.imported} nouveau(x) e-mail(s). L'analyse continue en arri\u00e8re-plan.`
                )
              }
            >
              {busy ? "Patientez..." : "Synchroniser"}
            </button>{" "}
            <button
              disabled={busy}
              onClick={() =>
                window.confirm("D\u00e9connecter ce compte ?") &&
                act(
                  () => api(`/connectors/${account.id}`, { method: "DELETE" }),
                  () => "Compte d\u00e9connect\u00e9."
                )
              }
            >
              {"D\u00e9connecter"}
            </button>
          </p>
        </div>
      ))}
    </>
  );
}

function Inbox() {
  const [messages, setMessages] = useState([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const pageSize = 20;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await api(
        `/messages?page=${page}&page_size=${pageSize}`
      );
      setMessages(result.items || []);
      setTotal(result.total || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <>
      <span className="eyebrow">MESSAGES</span>
      <h1>Boîte de réception</h1>
      <p>Tous vos messages simulés, regroupés au même endroit.</p>

      {error && <p className="error">{error}</p>}
      {loading ? (
        <p className="loading">Chargement des messages…</p>
      ) : (
        <>
          <MessageList messages={messages} />
          <div className="top" style={{ marginTop: 20 }}>
            <small>
              {total} message(s) · Page {page} sur {pageCount}
            </small>
            <div>
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((value) => Math.max(1, value - 1))}
              >
                Précédent
              </button>{" "}
              <button
                type="button"
                disabled={page >= pageCount}
                onClick={() =>
                  setPage((value) => Math.min(pageCount, value + 1))
                }
              >
                Suivant
              </button>
            </div>
          </div>
        </>
      )}
    </>
  );
}

function MessageDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [message, setMessage] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [replies, setReplies] = useState([]);
  const [tone, setTone] = useState("professional");
  const [intent, setIntent] = useState("accept");
  const [loading, setLoading] = useState(true);
  const [busyAnalysis, setBusyAnalysis] = useState(false);
  const [busyReply, setBusyReply] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadDetail = useCallback(async () => {
    const detail = await api(`/messages/${id}`);
    setMessage(detail.message);

    // The detail endpoint returns the latest analysis too. The dedicated
    // endpoint supplies the normalized task list and analysis status.
    try {
      const latestAnalysis = await api(`/analysis/${id}`);
      setAnalysis(latestAnalysis);
    } catch (err) {
      if (!String(err.message).includes("404")) throw err;
      setAnalysis(detail.analysis || null);
    }

    const savedReplies = await api(
      `/replies?message_id=${encodeURIComponent(id)}`
    );
    setReplies(savedReplies || []);
  }, [id]);

  useEffect(() => {
    let active = true;

    const initialLoad = async () => {
      setLoading(true);
      setError("");
      try {
        await loadDetail();
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    };

    initialLoad();
    return () => {
      active = false;
    };
  }, [loadDetail]);

  // Background analysis and reply generation are asynchronous on the server.
  // Refresh while one of them is still running so the completed result appears
  // without requiring a manual browser refresh.
  useEffect(() => {
    const analysisPending =
      analysis?.status === "core_done" ||
      analysis?.status === "pending" ||
      analysis?.status === "processing" ||
      analysis?.status === "enriching";

    const replyPending = replies.some(
      (item) => item.status === "generating"
    );

    if (!analysisPending && !replyPending) return undefined;

    let active = true;
    const timer = window.setInterval(async () => {
      try {
        await loadDetail();
      } catch (err) {
        if (active) setError(err.message);
      }
    }, 2000);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [analysis?.status, replies, loadDetail]);

  const runAnalysis = async () => {
    setBusyAnalysis(true);
    setError("");
    setNotice("");
    try {
      const result = await api(`/analysis/${id}?force=true`, {
        method: "POST",
      });
      setNotice(
        result.status === "completed"
          ? "L'analyse est déjà terminée."
          : "Analyse lancée. Les résultats seront actualisés automatiquement."
      );
      await loadDetail();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAnalysis(false);
    }
  };

  const generateReply = async () => {
    setBusyReply(true);
    setError("");
    setNotice("");
    try {
      await api(`/replies/${id}/generate`, {
        method: "POST",
        body: JSON.stringify({ tone, intent }),
      });
      setNotice("Brouillon cr\u00e9\u00e9. Rien n'est envoy\u00e9.");
      await loadDetail();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyReply(false);
    }
  };

  const updateTask = async (taskId, status) => {
    setError("");
    try {
      await api(
        `/tasks/${taskId}?status=${encodeURIComponent(status)}`,
        { method: "PATCH" }
      );
      await loadDetail();
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleRead = async () => {
    if (!message) return;
    setError("");
    try {
      await api(
        `/messages/${id}?is_read=${message.is_read ? "false" : "true"}`,
        { method: "PATCH" }
      );
      await loadDetail();
    } catch (err) {
      setError(err.message);
    }
  };

  const deleteMessage = async () => {
    if (!window.confirm("Supprimer définitivement ce message ?")) return;
    setError("");
    try {
      await api(`/messages/${id}`, { method: "DELETE" });
      navigate("/inbox");
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <p className="loading">Chargement du message…</p>;
  if (!message) {
    return (
      <>
        <p className="error">{error || "Message introuvable."}</p>
        <Link to="/inbox">← Retour à la boîte de réception</Link>
      </>
    );
  }

  const tasks = analysis?.tasks || [];
  const analysisStatus = analysis?.status || "non analysé";

  return (
    <>
      <Link to="/inbox">← Retour à la boîte de réception</Link>

      <div className="top" style={{ marginTop: 18 }}>
        <div>
          <span className="eyebrow">{message.platform || "MESSAGE"}</span>
          <h1>{message.subject || message.sender || "Détail du message"}</h1>
          <p>
            De : {message.sender || "Expéditeur inconnu"}
            {message.received_at
              ? ` · ${new Date(message.received_at).toLocaleString()}`
              : ""}
          </p>
        </div>
        <div>
          <button type="button" onClick={toggleRead}>
            {message.is_read ? "Marquer non lu" : "Marquer comme lu"}
          </button>{" "}
          <button type="button" onClick={deleteMessage}>
            Supprimer
          </button>
        </div>
      </div>

      {error && <p className="error">{error}</p>}
      {notice && <p>{notice}</p>}

      <div className="panel">
        <p dir="auto" style={{ whiteSpace: "pre-wrap" }}>
          {message.content}
        </p>
      </div>

      <h2>Analyse intelligente</h2>
      <div className="panel">
        <p>
          Statut : <b>{analysisStatus}</b>
        </p>
        <p>
          Catégorie : <b>{analysis?.category || "En attente"}</b>
        </p>
        <p>
          Confiance :{" "}
          <b>
            {analysis?.confidence == null
              ? "—"
              : `${(Number(analysis.confidence) * 100).toFixed(1)} %`}
          </b>
        </p>
        <p>
          Urgence : <b>{analysis?.urgency || "En attente"}</b>
        </p>
        <p>
          Sentiment : <b>{analysis?.sentiment || "En attente"}</b>
        </p>
        <p>
          Résumé :{" "}
          {analysis?.summary || "Résumé en attente ou non disponible."}
        </p>

        {analysis?.error_code && (
          <p className="error">Erreur d'analyse : {analysis.error_code}</p>
        )}

        <button
          type="button"
          onClick={runAnalysis}
          disabled={busyAnalysis}
        >
          {busyAnalysis ? "Lancement…" : "Lancer / relancer l'analyse"}
        </button>
      </div>

      <h2>Tâches détectées</h2>
      {tasks.length ? (
        tasks.map((task) => (
          <div className="panel" key={task.id}>
            <p>{task.description}</p>
            <small>Type : {task.kind || "task"} · Statut : {task.status || "todo"}</small>
            <p>
              {task.due_date
                ? `\u00c9ch\u00e9ance : ${new Date(task.due_date).toLocaleString("fr-FR", { timeZone: "UTC" })}`
                : "Aucune \u00e9ch\u00e9ance"}
            </p>
            <div style={{ marginTop: 10 }}>
              {task.status !== "done" && (
                <button
                  type="button"
                  onClick={() => updateTask(task.id, "done")}
                >
                  Terminer
                </button>
              )}{" "}
              {task.status !== "dismissed" && (
                <button
                  type="button"
                  onClick={() => updateTask(task.id, "dismissed")}
                >
                  Ignorer
                </button>
              )}
            </div>
          </div>
        ))
      ) : (
        <div className="panel">Aucune tâche détectée pour le moment.</div>
      )}

      <h2>Réponse suggérée</h2>
      <div className="panel">
        <label htmlFor="reply-intent">Votre intention</label>
        <select
          id="reply-intent"
          value={intent}
          onChange={(event) => setIntent(event.target.value)}
        >
          <option value="accept">Accepter</option>
          <option value="decline">Refuser</option>
          <option value="clarify">{"Demander une pr\u00e9cision"}</option>
        </select>{" "}
        <label htmlFor="reply-tone">Ton de la réponse</label>
        <select
          id="reply-tone"
          value={tone}
          onChange={(event) => setTone(event.target.value)}
        >
          <option value="professional">Professionnel</option>
          <option value="friendly">Amical</option>
          <option value="formal">Formel</option>
        </select>{" "}
        <button
          type="button"
          onClick={generateReply}
          disabled={busyReply}
        >
          {busyReply ? "Génération…" : "Générer un brouillon"}
        </button>

        {replies.length === 0 ? (
          <p>Aucun brouillon généré pour le moment.</p>
        ) : (
          replies.map((item) => (
            <div className="panel" key={item.id}>
              <p>
                <b>
                  {item.tone === "friendly"
                    ? "Amical"
                    : item.tone === "formal"
                      ? "Formel"
                      : "Professionnel"}
                </b>{" "}
                · {item.status}
              </p>
              {item.status === "generating" && (
                <p>Génération en cours…</p>
              )}
              {item.status === "failed" && (
                <p className="error">
                  La génération de cette réponse a échoué. Vous pouvez réessayer.
                </p>
              )}
              {(item.edited_text || item.generated_text) && (
                <p dir="auto" style={{ whiteSpace: "pre-wrap" }}>
                  {item.edited_text || item.generated_text}
                </p>
              )}
            </div>
          ))
        )}
      </div>
    </>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const currentUser = await api("/auth/me");
    setUser(currentUser);
    return currentUser;
  }, []);

  useEffect(() => {
    let active = true;

    api("/auth/me")
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const logout = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
    }
  };

  if (loading) {
    return <div className="loading">SmartInbox AI…</div>;
  }

  if (!user) {
    return <Login onLogin={refreshUser} />;
  }

  return (
    <div className="layout">
      <aside>
        <div className="brand">✦ SmartInbox AI</div>
        <nav>
          <NavLink to="/" end>
            Vue d'ensemble
          </NavLink>
          <NavLink to="/inbox">
            Boîte de réception
          </NavLink>
          <NavLink to="/history">
            Historique
          </NavLink>
          <NavLink to="/accounts">
            Comptes
          </NavLink>
        </nav>

        <div className="profile">
          <span>{user.email}</span>
          <button type="button" onClick={logout}>
            Déconnexion
          </button>
        </div>
      </aside>

      <main>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/inbox" element={<Inbox />} />
          <Route path="/history" element={<History />} />
          <Route path="/accounts" element={<Accounts />} />
          <Route path="/message/:id" element={<MessageDetail />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
