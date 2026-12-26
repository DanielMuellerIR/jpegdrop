#include <avif/avif.h>
#include <stdio.h>

enum PixelFormat {
    RGB8,
    RGBA8,
    GRAY16,
    RGBX16,
    RGBA16,
};

int jpegdrop_avif_abi_version(void);
void jpegdrop_avif_free(void *pixels);
int jpegdrop_avif_encode(const uint8_t *pixels, uint32_t width, uint32_t height,
                        int input_format, int subsampling, int quality, int speed,
                        int threads, void **output, size_t *output_size,
                        char *error, size_t error_size);

int jpegdrop_avif_abi_version(void)
{
    return 3;
}

void jpegdrop_avif_free(void *pixels)
{
    avifFree(pixels);
}

int jpegdrop_avif_encode(const uint8_t *pixels, uint32_t width, uint32_t height,
                        int input_format, int subsampling, int quality, int speed,
                        int threads, void **output, size_t *output_size,
                        char *error, size_t error_size)
{
    avifResult result = AVIF_RESULT_OK;
    avifRWData data = AVIF_DATA_EMPTY;
    avifEncoder *encoder = NULL;
    avifImage *image = avifImageCreate(width, height, 10, (avifPixelFormat)subsampling);
    if (!image) {
        result = AVIF_RESULT_OUT_OF_MEMORY;
        goto cleanup;
    }

    image->colorPrimaries = AVIF_COLOR_PRIMARIES_BT709;
    image->transferCharacteristics = AVIF_TRANSFER_CHARACTERISTICS_SRGB;
    image->matrixCoefficients = AVIF_MATRIX_COEFFICIENTS_BT601;
    avifRGBImage rgb;
    avifRGBImageSetDefaults(&rgb, image);
    // libavif liest aus rgb.pixels und legt die YUV- und Alphaplanes selbst an.
    rgb.pixels = (uint8_t *)pixels;
    switch (input_format) {
        case RGB8:
            rgb.format = AVIF_RGB_FORMAT_RGB;
            rgb.depth = 8;
            break;
        case RGBA8:
            rgb.format = AVIF_RGB_FORMAT_RGBA;
            rgb.depth = 8;
            break;
        case RGBX16:
        case RGBA16:
            rgb.format = AVIF_RGB_FORMAT_RGBA;
            rgb.ignoreAlpha = input_format == RGBX16;
            rgb.depth = 16;
            break;
        case GRAY16:
            rgb.format = AVIF_RGB_FORMAT_GRAY;
            rgb.depth = 16;
            break;
        default:
            result = AVIF_RESULT_INVALID_ARGUMENT;
            goto cleanup;
    }
    rgb.rowBytes = width * avifRGBImagePixelSize(&rgb);
    result = avifImageRGBToYUV(image, &rgb);
    if (result != AVIF_RESULT_OK) {
        goto cleanup;
    }

    encoder = avifEncoderCreate();
    if (!encoder) {
        result = AVIF_RESULT_OUT_OF_MEMORY;
        goto cleanup;
    }
    encoder->codecChoice = AVIF_CODEC_CHOICE_AOM;
    encoder->maxThreads = threads;
    encoder->speed = speed;
    encoder->quality = quality;
    encoder->qualityAlpha = AVIF_QUALITY_LOSSLESS;
    result = avifEncoderWrite(encoder, image, &data);

cleanup:
    if (result == AVIF_RESULT_OK) {
        *output = data.data;
        *output_size = data.size;
    } else {
        const char *reason = encoder && encoder->diag.error[0]
            ? encoder->diag.error
            : avifResultToString(result);
        snprintf(error, error_size, "%s", reason);
        avifRWDataFree(&data);
    }
    if (encoder) {
        avifEncoderDestroy(encoder);
    }
    if (image) {
        avifImageDestroy(image);
    }
    return result;
}
