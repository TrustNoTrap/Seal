package com.junkfood.seal

import com.junkfood.seal.util.DownloadUtil
import com.junkfood.seal.util.DownloadUtil.DownloadPreferences
import com.junkfood.seal.util.FORMAT_COMPATIBILITY
import com.junkfood.seal.util.FORMAT_QUALITY
import com.junkfood.seal.util.RES_1080P
import com.junkfood.seal.util.RES_4320P
import com.junkfood.seal.util.RES_HIGHEST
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
}
