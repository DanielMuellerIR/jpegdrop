#import <CoreImage/CoreImage.h>
#import <Accelerate/Accelerate.h>

// Core Image liest das Original direkt. Der Arbeitsfarbraum entspricht auch
// beim Zusammensetzen von Transparenz dem bisherigen sRGB-Verhalten.
int jpegdrop_avif_color(const void *source, size_t length, uint64_t expectedPixels,
                        uint32_t background, bool preserveAlpha, uint16_t *pixels,
                        uint32_t *width, uint32_t *height, bool *transparent);

int jpegdrop_avif_color(const void *source, size_t length, uint64_t expectedPixels,
                        uint32_t background, bool preserveAlpha, uint16_t *pixels,
                        uint32_t *width, uint32_t *height, bool *transparent)
{
    @autoreleasepool {
        NSData *data = [NSData dataWithBytesNoCopy:(void *)source length:length freeWhenDone:NO];
        CIImage *image = [CIImage imageWithData:data options:@{kCIImageApplyOrientationProperty: @YES}];
        if (!image) return -1;
        CGRect extent = image.extent;
        if (extent.size.width < 1 || extent.size.height < 1 ||
            extent.size.width > UINT32_MAX || extent.size.height > UINT32_MAX ||
            extent.size.width != floor(extent.size.width) || extent.size.height != floor(extent.size.height) ||
            extent.size.width * extent.size.height != expectedPixels) return 0;

        *width = (uint32_t)extent.size.width;
        *height = (uint32_t)extent.size.height;
        CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        if (!space) return 0;
        CIContext *context = [CIContext contextWithOptions:@{
            kCIContextWorkingColorSpace: (__bridge id)space,
            kCIContextWorkingFormat: @(kCIFormatRGBAf),
            kCIContextUseSoftwareRenderer: @YES
        }];
        CIRenderDestination *dest = [[CIRenderDestination alloc]
            initWithBitmapData:pixels width:*width height:*height
            bytesPerRow:(size_t)*width * 8 format:kCIFormatRGBA16];
        dest.colorSpace = space;
        CGColorSpaceRelease(space);
        dest.flipped = YES;
        dest.alphaMode = CIRenderDestinationAlphaUnpremultiplied;
        CIRenderTask *task = [context startTaskToRender:image fromRect:extent
            toDestination:dest atPoint:CGPointZero error:NULL];
        if (![task waitUntilCompletedAndReturnError:NULL]) return 0;

        const uint16_t bg[] = {((background >> 16) & 255) * 257,
                               ((background >> 8) & 255) * 257, (background & 255) * 257};
        *transparent = false;
        for (size_t i = 0; i < expectedPixels; ++i) {
            uint16_t *p = pixels + 4 * i;
            uint32_t alpha = p[3];
            if (alpha == 65535) continue;
            *transparent = true;
            if (preserveAlpha) break;
            for (int c = 0; c < 3; ++c) {
                p[c] = (p[c] * alpha + bg[c] * (65535u - alpha) + 32767u) / 65535u;
            }
            p[3] = 65535;
        }
        return 1;
    }
}

int jpegdrop_avif_scale(void *source, size_t width, size_t height,
                        void *target, size_t newWidth, size_t newHeight, bool alpha);

int jpegdrop_avif_scale(void *source, size_t width, size_t height,
                        void *target, size_t newWidth, size_t newHeight, bool alpha)
{
    vImage_Buffer input = {source, height, width, width * 8};
    vImage_Buffer output = {target, newHeight, newWidth, newWidth * 8};
    // Lanczos auf vormultiplizierten Kanälen vermeidet farbige Ränder.
    vImage_Buffer premultiplied = {0};
    if (alpha) {
        if (vImageBuffer_Init(&premultiplied, height, width, 64, kvImageNoFlags)) return 0;
        if (vImagePremultiplyData_RGBA16U(&input, &premultiplied, kvImageNoFlags)) {
            free(premultiplied.data);
            return 0;
        }
        input = premultiplied;
    }
    vImage_Error error = vImageScale_ARGB16U(&input, &output, NULL, kvImageHighQualityResampling);
    free(premultiplied.data);
    if (error) return 0;
    return !alpha || !vImageUnpremultiplyData_RGBA16U(&output, &output, kvImageNoFlags);
}
