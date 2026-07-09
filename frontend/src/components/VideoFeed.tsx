import { useRef, useEffect, useState, useCallback } from 'react'
import { Camera, CameraOff, Upload, ImageIcon, Film } from 'lucide-react'

export type MediaSource = 'camera' | 'image' | 'video'

interface VideoFeedProps {
  onFrame?: (blob: Blob) => void
  onImageUpload?: (file: File) => void
  onVideoUpload?: (file: File) => void
  isActive: boolean
  onToggle: () => void
  mediaSource: MediaSource
  onMediaSourceChange: (source: MediaSource) => void
  isProcessing?: boolean
  processingLabel?: string | null
  previewUrl?: string | null
}

const IMAGE_ACCEPT = 'image/*,.jpg,.jpeg,.png,.webp,.bmp,.gif'
const VIDEO_ACCEPT = 'video/mp4,video/webm,video/quicktime'

export default function VideoFeed({
  onFrame,
  onImageUpload,
  onVideoUpload,
  isActive,
  onToggle,
  mediaSource,
  onMediaSourceChange,
  isProcessing = false,
  processingLabel,
  previewUrl,
}: VideoFeedProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const imageInputRef = useRef<HTMLInputElement>(null)
  const videoInputRef = useRef<HTMLInputElement>(null)
  const [error, setError] = useState<string | null>(null)
  const [localPreview, setLocalPreview] = useState<string | null>(null)

  const startCamera = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera is not supported in this browser. Use Chrome or Edge on localhost.')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: 'user',
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      })
      streamRef.current = stream

      const video = videoRef.current
      if (!video) {
        stream.getTracks().forEach((track) => track.stop())
        setError('Camera preview failed to load. Click Start again.')
        return
      }

      video.srcObject = stream
      video.muted = true
      await video.play()
      setError(null)
    } catch (err) {
      const name = err instanceof DOMException ? err.name : ''
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        setError('Camera access denied. Allow camera in your browser settings, then reload.')
      } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        setError('No camera found. Connect a webcam or use the Image tab.')
      } else if (name === 'NotReadableError' || name === 'TrackStartError') {
        setError('Camera is in use by another app. Close it and try again.')
      } else {
        setError('Could not start camera. Use http://localhost:3000 in Chrome or Edge.')
      }
    }
  }, [])

  const stopCamera = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
    if (videoRef.current) videoRef.current.srcObject = null
  }, [])

  useEffect(() => {
    if (mediaSource === 'camera' && isActive) {
      void startCamera()
    } else {
      stopCamera()
    }
    return stopCamera
  }, [mediaSource, isActive, startCamera, stopCamera])

  useEffect(() => {
    if (mediaSource === 'camera' && localPreview) {
      URL.revokeObjectURL(localPreview)
      setLocalPreview(null)
    }
  }, [mediaSource, localPreview])

  useEffect(() => {
    if (mediaSource !== 'camera' || !isActive || !onFrame) return

    const interval = setInterval(() => {
      const video = videoRef.current
      const canvas = canvasRef.current
      if (!video || !canvas || video.readyState < 2) return

      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      const ctx = canvas.getContext('2d')
      if (!ctx) return

      ctx.save()
      ctx.translate(canvas.width, 0)
      ctx.scale(-1, 1)
      ctx.drawImage(video, 0, 0)
      ctx.restore()
      canvas.toBlob((blob) => {
        if (blob) onFrame(blob)
      }, 'image/jpeg', 0.8)
    }, 500)

    return () => clearInterval(interval)
  }, [mediaSource, isActive, onFrame])

  useEffect(() => {
    return () => {
      if (localPreview) URL.revokeObjectURL(localPreview)
    }
  }, [localPreview])

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (localPreview) URL.revokeObjectURL(localPreview)
    setLocalPreview(URL.createObjectURL(file))
    onImageUpload?.(file)
    e.target.value = ''
  }

  const handleVideoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (localPreview) URL.revokeObjectURL(localPreview)
    setLocalPreview(URL.createObjectURL(file))
    onVideoUpload?.(file)
    e.target.value = ''
  }

  const displayPreview =
    mediaSource === 'image' || mediaSource === 'video'
      ? (previewUrl ?? localPreview)
      : null
  const showLive = mediaSource === 'camera' && isActive
  const showCameraPlaceholder = mediaSource === 'camera' && !isActive && !error

  return (
    <div className="card">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Camera className="w-5 h-5 text-primary-400" />
          Sign Input
        </h2>
        <div className="flex flex-wrap gap-2">
          <div className="flex bg-gray-800 rounded-lg p-1 border border-gray-700">
            {([
              ['camera', Camera, 'Live'],
              ['image', ImageIcon, 'Image'],
              ['video', Film, 'Video'],
            ] as const).map(([id, Icon, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => onMediaSourceChange(id)}
                className={`flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium transition-colors ${
                  mediaSource === id
                    ? 'bg-primary-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {label}
              </button>
            ))}
          </div>
          {mediaSource === 'camera' && (
            <button onClick={onToggle} className={isActive ? 'btn-secondary' : 'btn-primary'}>
              {isActive ? (
                <><CameraOff className="w-4 h-4 inline mr-1" /> Stop</>
              ) : (
                <><Camera className="w-4 h-4 inline mr-1" /> Start</>
              )}
            </button>
          )}
        </div>
      </div>

      {mediaSource === 'image' && (
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <input
            ref={imageInputRef}
            type="file"
            accept={IMAGE_ACCEPT}
            className="hidden"
            onChange={handleImageChange}
          />
          <button
            type="button"
            onClick={() => imageInputRef.current?.click()}
            disabled={isProcessing}
            className="btn-primary flex items-center gap-2"
          >
            <Upload className="w-4 h-4" />
            Upload Image
          </button>
          <span className="text-xs text-gray-500">JPEG, PNG, WebP, BMP, GIF — max 15 MB</span>
        </div>
      )}

      {mediaSource === 'video' && (
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <input
            ref={videoInputRef}
            type="file"
            accept={VIDEO_ACCEPT}
            className="hidden"
            onChange={handleVideoChange}
          />
          <button
            type="button"
            onClick={() => videoInputRef.current?.click()}
            disabled={isProcessing}
            className="btn-primary flex items-center gap-2"
          >
            <Upload className="w-4 h-4" />
            Upload Video
          </button>
          <span className="text-xs text-gray-500">MP4, WebM, MOV — max 100 MB</span>
        </div>
      )}

      <div className="relative aspect-video bg-gray-950 rounded-lg overflow-hidden border border-gray-800">
        {mediaSource === 'camera' && (
          <video
            ref={videoRef}
            className={`w-full h-full object-cover ${showLive ? '' : 'hidden'}`}
            style={{ transform: 'scaleX(-1)' }}
            playsInline
            muted
            autoPlay
          />
        )}

        {error && mediaSource === 'camera' ? (
          <div className="absolute inset-0 flex items-center justify-center text-red-400 text-sm p-4 text-center z-10">
            {error}
          </div>
        ) : displayPreview ? (
          mediaSource === 'image' ? (
            <img
              src={displayPreview}
              alt="Uploaded sign"
              className="w-full h-full object-contain bg-black"
            />
          ) : (
            <video
              src={displayPreview}
              className="w-full h-full object-contain bg-black"
              controls
              muted
              playsInline
            />
          )
        ) : showLive ? (
          <div className="absolute top-3 left-3 flex items-center gap-2 bg-red-600/90 px-2 py-1 rounded text-xs font-medium z-10">
            <span className="w-2 h-2 bg-white rounded-full animate-pulse" />
            LIVE
          </div>
        ) : showCameraPlaceholder ? (
          <div className="absolute inset-0 flex items-center justify-center text-gray-500 text-sm p-6 text-center">
            Click Start to use your webcam for live sign detection
          </div>
        ) : mediaSource !== 'camera' ? (
          <div className="absolute inset-0 flex items-center justify-center text-gray-500 text-sm p-6 text-center">
            {mediaSource === 'image' && 'Upload an image with a clear hand sign'}
            {mediaSource === 'video' && 'Upload a video of ISL signs to analyze'}
          </div>
        ) : null}

        {isProcessing && (
          <div className="absolute inset-0 bg-black/60 flex items-center justify-center">
            <div className="text-center text-primary-200 text-sm px-4">
              <div className="w-8 h-8 border-2 border-primary-400 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
              {processingLabel ?? 'Processing…'}
            </div>
          </div>
        )}

        <canvas ref={canvasRef} className="hidden" />
      </div>
    </div>
  )
}
