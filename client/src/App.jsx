import { useState } from "react";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");

const VERIFY_POLL_ATTEMPTS = 5;
const VERIFY_POLL_DELAY_MS = 350;

function sleep(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

async function fetchJson(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {}),
    },
    ...options,
  });

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    const detail = body?.detail ?? "Something went wrong while talking to the API.";
    throw new Error(detail);
  }

  return {
    status: response.status,
    data: body,
  };
}

function App() {
  const [urlInput, setUrlInput] = useState("");
  const [result, setResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [verificationMessage, setVerificationMessage] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage("");
    setVerificationMessage("");

    try {
      const { status, data } = await fetchJson("/shorten", {
        method: "POST",
        body: JSON.stringify({
          url: urlInput.trim(),
        }),
      });
      setResult({
        ...data,
        wasExisting: status === 200,
      });
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleCopy() {
    if (!result) {
      return;
    }

    try {
      await navigator.clipboard.writeText(result.short_url);
      setVerificationMessage("Short URL copied to your clipboard.");
    } catch {
      setVerificationMessage("Clipboard access was blocked. You can still copy the link manually.");
    }
  }

  async function handleVerifyRedirect() {
    if (!result) {
      return;
    }

    setIsVerifying(true);
    setVerificationMessage("");

    const popup = window.open(result.short_url, "_blank", "noopener,noreferrer");
    if (!popup) {
      setIsVerifying(false);
      setVerificationMessage("Popup blocked. Open the short link manually to verify the redirect.");
      return;
    }

    try {
      let latest = result;
      for (let attempt = 0; attempt < VERIFY_POLL_ATTEMPTS; attempt += 1) {
        await sleep(VERIFY_POLL_DELAY_MS);
        const { data } = await fetchJson(`/urls/${result.code}`);
        latest = data;
        if (data.hit_count > result.hit_count) {
          setResult({
            ...result,
            ...data,
            wasExisting: result.wasExisting,
          });
          setVerificationMessage("Redirect verified. The hit counter increased after opening the short link.");
          setIsVerifying(false);
          return;
        }
      }

      setResult({
        ...result,
        ...latest,
        wasExisting: result.wasExisting,
      });
      setVerificationMessage("The short link opened, but the hit counter did not update in time. Try once more if the new tab was slow to load.");
    } catch (error) {
      setVerificationMessage(`Verification failed: ${error.message}`);
    } finally {
      setIsVerifying(false);
    }
  }

  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">Fast, idempotent, and easy to verify</p>
        <h1>Short links with a visible redirect trail.</h1>
        <p className="lede">
          Paste a long URL, mint a compact code, and confirm the redirect by watching the
          hit counter move.
        </p>
      </section>

      <section className="panel">
        <form className="url-form" onSubmit={handleSubmit}>
          <label className="field-label" htmlFor="long-url">
            Long URL
          </label>
          <div className="field-row">
            <input
              id="long-url"
              name="url"
              type="url"
              inputMode="url"
              autoComplete="url"
              placeholder="https://example.com/articles/great-read"
              value={urlInput}
              onChange={(event) => setUrlInput(event.target.value)}
              disabled={isSubmitting}
              required
            />
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Shortening..." : "Shorten URL"}
            </button>
          </div>
        </form>

        {errorMessage ? <p className="feedback error">{errorMessage}</p> : null}

        {result ? (
          <article className="result-card">
            <div className="result-header">
              <div>
                <p className="result-kicker">
                  {result.wasExisting ? "Existing mapping reused" : "Fresh short link created"}
                </p>
                <h2>{result.code}</h2>
              </div>
              <span className="hit-pill">{result.hit_count} hits</span>
            </div>

            <dl className="result-grid">
              <div>
                <dt>Short URL</dt>
                <dd>
                  <a href={result.short_url} target="_blank" rel="noreferrer">
                    {result.short_url}
                  </a>
                </dd>
              </div>
              <div>
                <dt>Destination</dt>
                <dd className="break">{result.long_url}</dd>
              </div>
              <div>
                <dt>Created</dt>
                <dd>{new Date(result.created_at).toLocaleString()}</dd>
              </div>
              <div>
                <dt>Last Redirect</dt>
                <dd>
                  {result.last_accessed_at
                    ? new Date(result.last_accessed_at).toLocaleString()
                    : "No redirect yet"}
                </dd>
              </div>
            </dl>

            <div className="result-actions">
              <button type="button" className="ghost" onClick={handleCopy}>
                Copy short URL
              </button>
              <button type="button" className="ghost" onClick={handleVerifyRedirect} disabled={isVerifying}>
                {isVerifying ? "Verifying..." : "Verify redirect"}
              </button>
            </div>

            {verificationMessage ? <p className="feedback info">{verificationMessage}</p> : null}
          </article>
        ) : (
          <aside className="panel-note">
            <p>Your shortened link will appear here with its redirect counter and verification tools.</p>
          </aside>
        )}
      </section>
    </main>
  );
}

export default App;
