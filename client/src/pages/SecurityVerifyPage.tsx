import { type FormEvent, useEffect, useRef, useState } from "react";
import { api, apiForm } from "../lib/api";

type Preview = {
  invitationId: string;
  invitationType: string;
  status: string;
  validFrom: string;
  expiresAt: string;
  description: string | null;
  visitor: { fullName: string; phone: string | null };
  building: { id: string; name: string; address: string };
  resident: { id: string; fullName: string; unitNumber: string | null };
  canEnter: boolean;
  alreadyInside: boolean;
  isOverdue: boolean;
  canExit: boolean;
};

export function SecurityVerifyPage() {
  const [code, setCode] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [photo, setPhoto] = useState<File | null>(null);
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameraOn, setCameraOn] = useState(false);

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  async function onLookup(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setPreview(null);
    setBusy(true);
    try {
      const data = await api<Preview>("/security/codes/lookup/", {
        method: "POST",
        body: JSON.stringify({ code: code.trim() }),
      });
      setPreview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lookup failed");
    } finally {
      setBusy(false);
    }
  }

  async function startCamera() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraOn(true);
    } catch {
      setError("Camera unavailable — use file upload instead.");
    }
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraOn(false);
  }

  async function captureFrame() {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", 0.85),
    );
    if (!blob) return;
    const file = new File([blob], "visitor.jpg", { type: "image/jpeg" });
    setPhoto(file);
    setPhotoPreview(URL.createObjectURL(blob));
    stopCamera();
  }

  function onFile(file: File | null) {
    setPhoto(file);
    if (photoPreview) URL.revokeObjectURL(photoPreview);
    setPhotoPreview(file ? URL.createObjectURL(file) : null);
  }

  async function onConfirmEntry() {
    if (!preview?.canEnter) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const form = new FormData();
      form.append("code", code.trim());
      if (photo) form.append("photo", photo);
      const result = await apiForm<Preview>("/security/codes/entry/", form);
      setPreview(result);
      setMessage("Entry recorded.");
      setCode("");
      setPhoto(null);
      if (photoPreview) URL.revokeObjectURL(photoPreview);
      setPhotoPreview(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Entry failed");
    } finally {
      setBusy(false);
    }
  }

  async function onConfirmLeave() {
    if (!preview?.canExit) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api<Preview>("/security/codes/exit/", {
        method: "POST",
        body: JSON.stringify({ code: code.trim() }),
      });
      setMessage("Exit recorded.");
      setPreview(null);
      setCode("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Exit failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <form onSubmit={onLookup} className="space-y-3 rounded-xl border border-grey bg-surface p-5">
        <h2 className="font-semibold text-charcoal">Verify access code</h2>
        <input
          inputMode="numeric"
          pattern="\d{4,10}"
          autoComplete="one-time-code"
          className="w-full rounded-md border border-grey px-4 py-4 text-center font-mono text-3xl tracking-[0.3em]"
          placeholder="••••••"
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 10))}
          required
        />
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-bronze hover:bg-bronze-dark px-4 py-4 text-lg font-medium text-white disabled:opacity-60"
        >
          Look up
        </button>
      </form>

      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      {message ? <p className="text-sm text-bronze">{message}</p> : null}

      {preview ? (
        <section className="space-y-4 rounded-xl border border-grey bg-surface p-5">
          <div>
            <p className="text-sm text-muted">Visitor</p>
            <p className="text-xl font-semibold text-charcoal">
              {preview.visitor.fullName}
            </p>
            {preview.visitor.phone ? (
              <p className="text-sm text-muted">{preview.visitor.phone}</p>
            ) : null}
          </div>
          <dl className="grid gap-2 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-muted">Building</dt>
              <dd>{preview.building.name}</dd>
            </div>
            <div>
              <dt className="text-muted">Resident / unit</dt>
              <dd>
                {preview.resident.fullName}
                {preview.resident.unitNumber
                  ? ` · ${preview.resident.unitNumber}`
                  : ""}
              </dd>
            </div>
            <div>
              <dt className="text-muted">Type</dt>
              <dd>{preview.invitationType}</dd>
            </div>
            <div>
              <dt className="text-muted">Valid until</dt>
              <dd>{new Date(preview.expiresAt).toLocaleString()}</dd>
            </div>
          </dl>

          {preview.alreadyInside && preview.canExit ? (
            <div className="space-y-3 border-t border-grey pt-4">
              <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-800">
                Already inside. Enter the same guest code to confirm leave.
              </p>
              <button
                type="button"
                disabled={busy || !code.trim()}
                onClick={onConfirmLeave}
                className="w-full rounded-md bg-charcoal px-4 py-4 text-lg font-medium text-white disabled:opacity-60"
              >
                Confirm leave
              </button>
            </div>
          ) : null}

          {preview.alreadyInside && !preview.canExit ? (
            <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-800">
              Already inside (overdue). The guest code cannot be used to leave —
              record exit from the Overdue or Inside list.
            </p>
          ) : null}

          {preview.canEnter ? (
            <div className="space-y-3 border-t border-grey pt-4">
              <p className="text-sm font-medium text-charcoal">
                Optional visitor photo
              </p>
              {cameraOn ? (
                <div className="space-y-2">
                  <video
                    ref={videoRef}
                    className="w-full rounded-lg bg-charcoal"
                    playsInline
                    muted
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      className="flex-1 rounded-md bg-charcoal px-4 py-3 text-white"
                      onClick={captureFrame}
                    >
                      Capture
                    </button>
                    <button
                      type="button"
                      className="rounded-md border border-grey px-4 py-3"
                      onClick={stopCamera}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="rounded-md border border-grey px-4 py-3 text-sm"
                    onClick={startCamera}
                  >
                    Use camera
                  </button>
                  <label className="cursor-pointer rounded-md border border-grey px-4 py-3 text-sm">
                    Choose file
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="hidden"
                      onChange={(e) => onFile(e.target.files?.[0] ?? null)}
                    />
                  </label>
                </div>
              )}
              {photoPreview ? (
                <img
                  src={photoPreview}
                  alt="Visitor preview"
                  className="max-h-48 rounded-lg border border-grey object-cover"
                />
              ) : null}
              <button
                type="button"
                disabled={busy}
                onClick={onConfirmEntry}
                className="w-full rounded-md bg-bronze hover:bg-bronze-dark px-4 py-4 text-lg font-medium text-white disabled:opacity-60"
              >
                Confirm entry
              </button>
            </div>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
