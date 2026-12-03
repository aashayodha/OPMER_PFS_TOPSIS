// Junta a faixa de vídeo (sem som) e a narração em um único MP4 (H.264 + AAC).
// Usa apenas o AVFoundation do macOS: nenhum programa extra é necessário.
// Uso: swift juntar_audio.swift video.mp4 narracao.wav saida.mp4
import AVFoundation
import Foundation

let args = CommandLine.arguments
guard args.count == 4 else {
    print("uso: swift juntar_audio.swift video.mp4 narracao.wav saida.mp4"); exit(2)
}
let video = AVURLAsset(url: URL(fileURLWithPath: args[1]))
let audio = AVURLAsset(url: URL(fileURLWithPath: args[2]))
let saida = URL(fileURLWithPath: args[3])
try? FileManager.default.removeItem(at: saida)

let comp = AVMutableComposition()
guard let vSrc = video.tracks(withMediaType: .video).first,
      let aSrc = audio.tracks(withMediaType: .audio).first,
      let vDst = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid),
      let aDst = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)
else { print("faixas não encontradas"); exit(1) }

let duracao = CMTimeMinimum(video.duration, audio.duration)
try vDst.insertTimeRange(CMTimeRange(start: .zero, duration: duracao), of: vSrc, at: .zero)
try aDst.insertTimeRange(CMTimeRange(start: .zero, duration: duracao), of: aSrc, at: .zero)

guard let exp = AVAssetExportSession(asset: comp, presetName: AVAssetExportPreset1920x1080) else {
    print("exportação indisponível"); exit(1)
}
exp.outputURL = saida
exp.outputFileType = .mp4
exp.shouldOptimizeForNetworkUse = true
let fim = DispatchSemaphore(value: 0)
exp.exportAsynchronously { fim.signal() }
fim.wait()
if exp.status == .completed {
    print("ok", CMTimeGetSeconds(duracao))
} else {
    print("falhou:", exp.error?.localizedDescription ?? "?"); exit(1)
}
