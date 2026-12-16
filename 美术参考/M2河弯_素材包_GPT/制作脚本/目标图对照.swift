// swift 目标图对照.swift <素材目录>。只制作审阅图，不改源 PNG。
import Foundation
import AppKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
let pack=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true), project=pack.deletingLastPathComponent().deletingLastPathComponent(), orig=project.appendingPathComponent("场景/风过青湾/预览/M2_交付/02_成图"), out=pack.appendingPathComponent("预览与说明/三机位原渲染与目标图.jpg")
let w=1680,h=1572,cs=CGColorSpace(name:CGColorSpace.sRGB)!,ctx=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:cs,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue|CGBitmapInfo.byteOrder32Big.rawValue)!
NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current=NSGraphicsContext(cgContext:ctx,flipped:false);NSGraphicsContext.current?.imageInterpolation = .high
func box(_ x:Int,_ y:Int,_ ww:Int,_ hh:Int)->CGRect{CGRect(x:x,y:h-y-hh,width:ww,height:hh)}
func tint(_ v:UInt)->NSColor{NSColor(srgbRed:CGFloat(v>>16&255)/255,green:CGFloat(v>>8&255)/255,blue:CGFloat(v&255)/255,alpha:1)}
func label(_ s:String,_ x:Int,_ y:Int,_ sz:CGFloat,_ bold:Bool=false){let attrs:[NSAttributedString.Key:Any]=[.font:NSFont.systemFont(ofSize:sz,weight:bold ? .semibold:.regular),.foregroundColor:tint(0xDEDFD0)];(s as NSString).draw(at:CGPoint(x:CGFloat(x),y:CGFloat(h-y)-sz*1.28),withAttributes:attrs)}
func image(_ u:URL,_ x:Int,_ y:Int){let src=CGImageSourceCreateWithURL(u as CFURL,nil)!,im=CGImageSourceCreateImageAtIndex(src,0,nil)!;ctx.draw(im,in:box(x,y,800,450))}
tint(0x1D2C27).setFill();box(0,0,w,h).fill();label("风过青湾   /   河弯画风目标",30,16,31,true);label("同机位对照     左：M2 的 EEVEE 原始渲染      右：本机水粉笔触重绘 · 仅供画风参考",31,64,18)
for (i,row) in [("BankDetail","低飞贴岸"),("BankReverse","反向回望"),("TexStone","主石近观")].enumerated(){let y=111+i*480;label(row.1+"   /   "+row.0,31,y,16,true);image(orig.appendingPathComponent("改后_"+row.0+".png"),30,y+25);image(pack.appendingPathComponent("TARGET_"+row.0+".png"),850,y+25)}
NSGraphicsContext.restoreGraphicsState();let dest=CGImageDestinationCreateWithURL(out as CFURL,UTType.jpeg.identifier as CFString,1,nil)!;CGImageDestinationAddImage(dest,ctx.makeImage()!,[kCGImageDestinationLossyCompressionQuality:0.95] as CFDictionary);precondition(CGImageDestinationFinalize(dest));print(out.lastPathComponent)
