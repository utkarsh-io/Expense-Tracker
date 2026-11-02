import { useRef, useState } from 'react'
import { ImagePlus, Trash2 } from 'lucide-react'

type ImageAttachment = { id: string; url: string; original_filename: string }

export function AttachmentGallery({ attachments, onUpload, onDelete }: {
  attachments: ImageAttachment[]
  onUpload?: (file: File) => Promise<void>
  onDelete?: (id: string) => Promise<void>
}) {
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const upload = async (file?: File) => {
    if (!file || !onUpload) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Choose a JPEG, PNG, or WebP image.'); return
    }
    if (file.size > 10 * 1024 * 1024 || file.size === 0) {
      setError('Choose an image under 10 MB.'); return
    }
    setBusy(true); setError(null)
    try { await onUpload(file) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not upload image.') }
    finally { setBusy(false); if (input.current) input.current.value = '' }
  }

  const remove = async (id: string) => {
    if (!onDelete || !window.confirm('Remove this image?')) return
    setBusy(true); setError(null)
    try { await onDelete(id) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not remove image.') }
    finally { setBusy(false) }
  }

  return <section className="detail-section attachment-section">
    <div className="section-title compact"><h2>Receipts & images</h2><span>{attachments.length}/5</span></div>
    {attachments.length ? <div className="attachment-gallery">
      {attachments.map(item => <div className="attachment-tile" key={item.id}>
        <a href={item.url} target="_blank" rel="noreferrer"><img src={item.url} alt={item.original_filename} /><span>{item.original_filename}</span></a>
        {onDelete && <button type="button" className="attachment-delete" disabled={busy} aria-label={`Remove ${item.original_filename}`} onClick={() => remove(item.id)}><Trash2 size={15} /></button>}
      </div>)}
    </div> : <p className="attachment-empty">No images attached yet.</p>}
    {onUpload && attachments.length < 5 && <><input ref={input} className="sr-only" type="file" accept="image/jpeg,image/png,image/webp" onChange={event => upload(event.target.files?.[0])} /><button className="secondary-button attachment-add" type="button" disabled={busy} onClick={() => input.current?.click()}><ImagePlus size={18} />{busy ? 'Uploading…' : 'Add image'}</button><p className="attachment-hint">JPEG, PNG or WebP · up to 10 MB</p></>}
    {error && <p className="form-error" role="alert">{error}</p>}
  </section>
}
