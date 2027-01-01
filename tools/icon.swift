import AppKit
import Foundation

// Re-render every point size, using the exact same Cycles model as the garage.
let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory:true)
guard let car = NSImage(contentsOfFile: "art/mark/Button.png") else {
    fatalError("Run Blender with tools/icon_car.py first.")
}
try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true)
func colour(_ hex:Int) -> NSColor {
    NSColor(srgbRed:CGFloat((hex>>16)&255)/255, green:CGFloat((hex>>8)&255)/255,
            blue:CGFloat(hex&255)/255, alpha:1)
}
for base in [16,32,128,256,512] {
    for scale in [1,2] {
        let size=base*scale
        let image=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:size,pixelsHigh:size,bitsPerSample:8,
            samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        let context=NSGraphicsContext(bitmapImageRep:image)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current=context
        context.imageInterpolation = .high
        let s=CGFloat(size)/1024
        context.cgContext.scaleBy(x:s,y:s)
        let background=NSBezierPath(roundedRect:NSRect(x:85,y:85,width:854,height:854),xRadius:192,yRadius:192)
        NSGraphicsContext.saveGraphicsState()
        let shadow=NSShadow()
        shadow.shadowOffset=NSSize(width:0,height:-20*s)
        shadow.shadowBlurRadius = 22*s
        shadow.shadowColor = colour(0x291229).withAlphaComponent(0.35)
        shadow.set()
        colour(0xe75916).setFill()
        background.fill()
        NSGraphicsContext.restoreGraphicsState()
        NSGraphicsContext.saveGraphicsState()
        background.addClip()
        NSGradient(colors: [colour(0xe84618),colour(0xff9a18),colour(0xffdf6c)])!.draw(in:background,angle:71)
        // The two cream bonnet stripes and a chequered paper-tape finish.
        for x in [-218,-33] {
            let path=NSBezierPath()
            path.move(to:.init(x:x,y:0))
            path.relativeLine(to:.init(x:133,y:0))
            path.relativeLine(to:.init(x:908,y:1024))
            path.relativeLine(to:.init(x:-133,y:0))
            path.close()
            colour(0xffefcf).withAlphaComponent(0.81).setFill()
            path.fill()
        }
        let grid=context.cgContext
        grid.saveGState()
        grid.translateBy(x:863,y:39)
        grid.rotate(by:.pi/4)
        for j in 0..<2 {
            for i in -5..<6 where (i+j)%2==0 {
                colour(0x7d1b14).withAlphaComponent(0.36).setFill()
                NSBezierPath(rect:NSRect(x:i*76,y:138+j*76,width:76,height:76)).fill()
            }
        }
        grid.restoreGState()
        colour(0xfff8d3).withAlphaComponent(0.5).setStroke()
        background.lineWidth = 9
        background.stroke()
        NSGraphicsContext.restoreGraphicsState()
        shadow.shadowColor = colour(0x512008).withAlphaComponent(0.62)
        shadow.shadowBlurRadius = 24*s
        shadow.shadowOffset = .init(width:0,height:-30*s)
        shadow.set()
        let side:CGFloat = size<=64 ? 938:899
        car.draw(in:NSRect(x:512-side/2,y:512-side/2,width:side,height:side),
            from:.zero,operation:.sourceOver,fraction:1)
        NSGraphicsContext.restoreGraphicsState()
        let suffix=scale==1 ? "" : "@2x"
        try image.representation(using:.png,properties:[:])!
            .write(to:folder.appendingPathComponent("icon_\(base)x\(base)\(suffix).png"))
    }
}
