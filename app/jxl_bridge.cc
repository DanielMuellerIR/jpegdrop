#include <jxl/decode.h>
#include <jxl/encode.h>

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <memory>

namespace {

using Encoder = std::unique_ptr<JxlEncoder, decltype(&JxlEncoderDestroy)>;
using Decoder = std::unique_ptr<JxlDecoder, decltype(&JxlDecoderDestroy)>;
using Buffer = std::unique_ptr<uint8_t, decltype(&std::free)>;

bool grow(Buffer& buffer, size_t& capacity) {
    if (capacity > SIZE_MAX / 2) {
        return false;
    }
    const size_t new_capacity = capacity ? capacity * 2 : 65536;
    auto* previous = buffer.release();
    auto* larger = static_cast<uint8_t*>(std::realloc(previous, new_capacity));
    if (!larger) {
        buffer.reset(previous);
        return false;
    }
    buffer.reset(larger);
    capacity = new_capacity;
    return true;
}

bool finish_encoding(JxlEncoder* encoder, uint8_t** output, size_t* output_size) {
    JxlEncoderCloseInput(encoder);
    Buffer buffer(nullptr, std::free);
    size_t written = 0;
    size_t capacity = 0;
    while (grow(buffer, capacity)) {
        uint8_t* next = buffer.get() + written;
        size_t available = capacity - written;
        const auto status = JxlEncoderProcessOutput(encoder, &next, &available);
        written = capacity - available;
        if (status == JXL_ENC_SUCCESS) {
            *output = buffer.release();
            *output_size = written;
            return true;
        }
        if (status != JXL_ENC_NEED_MORE_OUTPUT) {
            return false;
        }
    }
    return false;
}

Decoder make_decoder(const uint8_t* data, size_t size, int events) {
    Decoder decoder(JxlDecoderCreate(nullptr), JxlDecoderDestroy);
    if (!decoder || JxlDecoderSubscribeEvents(decoder.get(), events) != JXL_DEC_SUCCESS ||
        JxlDecoderSetInput(decoder.get(), data, size) != JXL_DEC_SUCCESS) {
        decoder.reset();
        return decoder;
    }
    JxlDecoderCloseInput(decoder.get());
    return decoder;
}

}  // namespace

#define JPEGDROP_EXPORT extern "C" __attribute__((visibility("default")))

JPEGDROP_EXPORT void jpegdrop_jxl_free(void* data) {
    std::free(data);
}

JPEGDROP_EXPORT int jpegdrop_jxl_encode(
    const uint8_t* pixels, size_t size, uint32_t width, uint32_t height,
    uint32_t channels, float distance, uint8_t** output, size_t* output_size) {
    Encoder encoder(JxlEncoderCreate(nullptr), JxlEncoderDestroy);
    if (!encoder) {
        return false;
    }
    const bool alpha = channels == 4;
    const bool lossless = distance == 0.0f;
    JxlBasicInfo info;
    JxlEncoderInitBasicInfo(&info);
    info.xsize = width;
    info.ysize = height;
    info.bits_per_sample = 8;
    info.uses_original_profile = lossless;
    info.num_extra_channels = alpha ? 1 : 0;
    info.alpha_bits = alpha ? 8 : 0;
    JxlColorEncoding color;
    JxlColorEncodingSetToSRGB(&color, JXL_FALSE);
    if (JxlEncoderSetBasicInfo(encoder.get(), &info) != JXL_ENC_SUCCESS ||
        JxlEncoderSetColorEncoding(encoder.get(), &color) != JXL_ENC_SUCCESS) {
        return false;
    }

    auto* frame = JxlEncoderFrameSettingsCreate(encoder.get(), nullptr);
    if (!frame) {
        return false;
    }
    const auto quality_status = lossless
        ? JxlEncoderSetFrameLossless(frame, JXL_TRUE)
        : JxlEncoderSetFrameDistance(frame, distance);
    if (quality_status != JXL_ENC_SUCCESS) {
        return false;
    }
    // Der Alphakanal bleibt auch bei verlustbehafteter Farbe erhalten.
    if (alpha && (JxlEncoderSetExtraChannelDistance(frame, 0, 0.0f) != JXL_ENC_SUCCESS ||
                  JxlEncoderFrameSettingsSetOption(frame, JXL_ENC_FRAME_SETTING_STRIP_ALPHA, 0) !=
                      JXL_ENC_SUCCESS)) {
        return false;
    }

    const JxlPixelFormat format{channels, JXL_TYPE_UINT8, JXL_NATIVE_ENDIAN, 0};
    if (JxlEncoderAddImageFrame(frame, &format, pixels, size) != JXL_ENC_SUCCESS) {
        return false;
    }
    return finish_encoding(encoder.get(), output, output_size);
}

JPEGDROP_EXPORT int jpegdrop_jxl_transcode(
    const uint8_t* data, size_t size, uint8_t** output, size_t* output_size) {
    Encoder encoder(JxlEncoderCreate(nullptr), JxlEncoderDestroy);
    if (!encoder || JxlEncoderStoreJPEGMetadata(encoder.get(), JXL_TRUE) != JXL_ENC_SUCCESS) {
        return false;
    }
    auto* frame = JxlEncoderFrameSettingsCreate(encoder.get(), nullptr);
    if (!frame || JxlEncoderAddJPEGFrame(frame, data, size) != JXL_ENC_SUCCESS) {
        return false;
    }
    return finish_encoding(encoder.get(), output, output_size);
}

JPEGDROP_EXPORT int jpegdrop_jxl_decode(
    const uint8_t* data, size_t size, uint32_t* width, uint32_t* height,
    uint32_t* channels, uint8_t** output, size_t* output_size) {
    Buffer buffer(nullptr, std::free);
    auto decoder = make_decoder(data, size, JXL_DEC_BASIC_INFO | JXL_DEC_FULL_IMAGE);
    if (!decoder || JxlDecoderProcessInput(decoder.get()) != JXL_DEC_BASIC_INFO) {
        return false;
    }
    JxlBasicInfo info;
    if (JxlDecoderGetBasicInfo(decoder.get(), &info) != JXL_DEC_SUCCESS ||
        info.have_animation || JxlDecoderProcessInput(decoder.get()) != JXL_DEC_NEED_IMAGE_OUT_BUFFER) {
        return false;
    }

    const JxlPixelFormat format{info.alpha_bits ? 4u : 3u, JXL_TYPE_UINT8, JXL_NATIVE_ENDIAN, 0};
    size_t buffer_size = 0;
    if (JxlDecoderImageOutBufferSize(decoder.get(), &format, &buffer_size) != JXL_DEC_SUCCESS) {
        return false;
    }
    buffer.reset(static_cast<uint8_t*>(std::malloc(buffer_size)));
    if (!buffer ||
        JxlDecoderSetImageOutBuffer(decoder.get(), &format, buffer.get(), buffer_size) !=
            JXL_DEC_SUCCESS ||
        JxlDecoderProcessInput(decoder.get()) != JXL_DEC_FULL_IMAGE) {
        return false;
    }
    *width = info.xsize;
    *height = info.ysize;
    *channels = format.num_channels;
    *output = buffer.release();
    *output_size = buffer_size;
    return true;
}

JPEGDROP_EXPORT int jpegdrop_jxl_reconstruct(
    const uint8_t* data, size_t size, uint8_t** output, size_t* output_size) {
    Buffer buffer(nullptr, std::free);
    auto decoder = make_decoder(data, size, JXL_DEC_JPEG_RECONSTRUCTION | JXL_DEC_FULL_IMAGE);
    if (!decoder || JxlDecoderProcessInput(decoder.get()) != JXL_DEC_JPEG_RECONSTRUCTION) {
        return false;
    }
    size_t written = 0;
    size_t capacity = 0;
    while (grow(buffer, capacity)) {
        if (JxlDecoderSetJPEGBuffer(decoder.get(), buffer.get() + written, capacity - written) !=
            JXL_DEC_SUCCESS) {
            return false;
        }
        const auto status = JxlDecoderProcessInput(decoder.get());
        written = capacity - JxlDecoderReleaseJPEGBuffer(decoder.get());
        if (status == JXL_DEC_FULL_IMAGE) {
            *output = buffer.release();
            *output_size = written;
            return true;
        }
        if (status != JXL_DEC_JPEG_NEED_MORE_OUTPUT) {
            return false;
        }
    }
    return false;
}
