package com.junkfood.seal

import com.junkfood.seal.util.DownloadUtil
import com.junkfood.seal.util.DownloadUtil.DownloadPreferences
import com.junkfood.seal.util.FORMAT_COMPATIBILITY
import com.junkfood.seal.util.FORMAT_QUALITY
import com.junkfood.seal.util.HIGH
import com.junkfood.seal.util.M4A
import com.junkfood.seal.util.MEDIUM
import com.junkfood.seal.util.OPUS
import com.junkfood.seal.util.RES_1080P
import com.junkfood.seal.util.RES_4320P
import com.junkfood.seal.util.RES_HIGHEST
import com.junkfood.seal.util.ULTRA_LOW
import org.junit.Assert.assertEquals
import org.junit.Test

class FormatSorterTest {

    private fun sorter(
        resolution: Int = RES_HIGHEST,
        format: Int = FORMAT_QUALITY,
        preferHdr: Boolean = false,
        preferHighFps: Boolean = false,
        av1Supported: Boolean = false,
    ): String =
        with(DownloadUtil) {
            DownloadPreferences.EMPTY
                .copy(
                    videoResolution = resolution,
                    videoFormat = format,
                    preferHdr = preferHdr,
                    preferHighFps = preferHighFps,
                    supportAv1HardwareDecoding = av1Supported,
                )
                .toFormatSorter()
        }

    @Test
    fun highestQualitySortsByResolutionFirst() {
        assertEquals("res,vcodec:vp9.2", sorter())
        assertEquals("res,vcodec:av01", sorter(av1Supported = true))
    }

    @Test
    fun eightKResolutionIsSupported() {
        assertEquals("res:4320,vcodec:vp9.2", sorter(resolution = RES_4320P))
        assertEquals("res:1080,vcodec:vp9.2", sorter(resolution = RES_1080P))
    }

    @Test
    fun higherQualityOptionsAreAppended() {
        assertEquals(
            "res,hdr:12,fps,vcodec:vp9.2",
            sorter(preferHdr = true, preferHighFps = true),
        )
    }

    @Test
    fun compatibilityModeKeepsCodecPreferenceFirst() {
        assertEquals("proto,vcodec:h264,ext,res", sorter(format = FORMAT_COMPATIBILITY))
    }

    private fun audioSorter(
        useCustomPreset: Boolean = false,
        format: Int = 0,
        quality: Int = 0,
    ): String =
        with(DownloadUtil) {
            DownloadPreferences.EMPTY
                .copy(
                    useCustomAudioPreset = useCustomPreset,
                    audioFormat = format,
                    audioQuality = quality,
                )
                .toAudioOnlyFormatSorter()
        }

    @Test
    fun bestAudioPresetSortsByHighestBitrate() {
        assertEquals("abr", audioSorter())
        assertEquals("abr", audioSorter(useCustomPreset = true))
    }

    @Test
    fun customAudioPresetCombinesCodecAndBitrate() {
        assertEquals("acodec:opus,abr", audioSorter(useCustomPreset = true, format = OPUS))
        assertEquals(
            "acodec:aac,abr~192",
            audioSorter(useCustomPreset = true, format = M4A, quality = HIGH),
        )
        assertEquals("abr~128", audioSorter(useCustomPreset = true, quality = MEDIUM))
        assertEquals("abr~32", audioSorter(useCustomPreset = true, quality = ULTRA_LOW))
    }
}
