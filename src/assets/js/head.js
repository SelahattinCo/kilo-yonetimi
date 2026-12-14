/* Sayfa çizilmeden önce çalışır (gömülü): cihazı ve inceleme modunu işaretler. */
(function (d, n) {
  var h = d.documentElement, u = n.userAgent || "", os = "desktop";
  if (/android/i.test(u)) os = "android";
  else if (/iphone|ipad|ipod/i.test(u) || (/macintosh/i.test(u) && n.maxTouchPoints > 1)) os = "ios";
  h.setAttribute("data-os", os);
  if (/FBAN|FBAV|FB_IAB|Instagram|TikTok|musical_ly|Bytedance|Snapchat|Line\/|LinkedInApp|Twitter/i.test(u)) h.setAttribute("data-inapp", "1");
  if (/[?&]inceleme=1(&|$)/.test(location.search)) h.className += " inceleme";
})(document, navigator);
