package com.qshield.backend;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/** Sidecar responses shaped like AnalyzeResponse in docs/api/openapi.yaml. */
public final class Fixtures {
    private static final ObjectMapper M = new ObjectMapper();

    private Fixtures() {
    }

    public static JsonNode analyzeResponse(String subject, String c1Verdict, double c1Score,
                                           String c4Verdict, double c4Score) {
        try {
            String r = """
                {"email": {"subject": "%s", "sender": "it@bank.example", "bodyText": "Scan the code",
                           "imageCount": 1, "links": []},
                 "results": {
                   "C1": %s, "C2": %s, "C3": %s,
                   "C4": %s}}""".formatted(subject,
                    result("C1", c1Verdict, c1Score, false), result("C2", c1Verdict, c1Score, false),
                    result("C3", c1Verdict, c1Score, false), result("C4", c4Verdict, c4Score, true));
            return M.readTree(r);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    private static String result(String cfg, String verdict, double score, boolean qr) {
        String url = qr
                ? "{\"segment\":\"url\",\"applicable\":true,\"score\":%s,\"evidence\":{\"urls\":[{\"url\":\"https://login-verify.example\",\"score\":%s}]}}".formatted(score, score)
                : "{\"segment\":\"url\",\"applicable\":false,\"score\":null,\"evidence\":{}}";
        String qrs = qr
                ? "[{\"payload\":\"https://login-verify.example\",\"source\":\"image\",\"decoder\":\"zxing-cpp\",\"image_index\":0,\"bbox\":null}]"
                : "[]";
        return """
            {"config":"%s","verdict":"%s","score":%s,"threshold":0.5,
             "segments":[{"segment":"text","applicable":true,"score":0.2,"evidence":{}},%s],
             "ocr":[],"qr_codes":%s,"timings_ms":{"text":1.0},"model_versions":{"text":"stub_keywords"}}"""
                .formatted(cfg, verdict, score, url, qrs);
    }

    /** multipart/related email with one inline PNG part, like the V1 demo variant. */
    public static byte[] emlWithImage(byte[] png) {
        String b64 = java.util.Base64.getMimeEncoder().encodeToString(png);
        return ("""
            From: it@bank.example
            To: user@example.com
            Subject: Scan to verify
            MIME-Version: 1.0
            Content-Type: multipart/mixed; boundary="XX"

            --XX
            Content-Type: text/plain; charset=utf-8

            Scan the code below.
            --XX
            Content-Type: image/png
            Content-Disposition: attachment; filename="qr.png"
            Content-Transfer-Encoding: base64

            %s
            --XX--
            """.formatted(b64)).replace("\n", "\r\n").getBytes(java.nio.charset.StandardCharsets.US_ASCII);
    }
}
