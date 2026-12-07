const PHOTO_LIMIT = 9;

function discardCrops(paths) {
  if (!paths || !paths.length || !wx.getFileSystemManager) return;
  const files = wx.getFileSystemManager();
  for (const filePath of paths) files.unlink({ filePath, fail() {} });
}

function photoContext() {
  const { familyId, localActorId, selectedChildId, currentMember } = getApp().globalData;
  return () => {
    const current = getApp().globalData;
    return current.familyId === familyId && current.localActorId === localActorId
      && current.selectedChildId === selectedChildId
      && current.currentMember?.id === currentMember?.id && current.currentMember?.role !== "viewer";
  };
}

async function assertPhotosAvailable(paths) {
  if (!wx.getFileInfo) return;
  for (const filePath of paths) {
    await new Promise((resolve, reject) => wx.getFileInfo({
      filePath, success: resolve, fail: () => reject(new Error("待传照片已失效，请重新选择"))
    }));
  }
}

function chooseLearningPhotos(count, entry, isCurrent) {
  return new Promise((resolve, reject) => {
    if (!wx.chooseMedia) return reject(new Error("当前微信版本无法选择照片，可直接填写学习内容"));
    wx.chooseMedia({
      count,
      mediaType: ["image"],
      sourceType: entry === "resume" ? ["album", "camera"] : ["camera", "album"],
      sizeType: ["compressed"],
      success({ tempFiles = [] }) {
        const paths = tempFiles.map((item) => item && item.tempFilePath).filter(Boolean).slice(0, count);
        if (!paths.length || !isCurrent()) return resolve(null);
        wx.navigateTo({
          url: "/pages/learning-photo-crop/index",
          events: {
            learningPhotosDone(result) {
              if (isCurrent()) resolve(result);
              else { discardCrops(result?.owned); resolve(null); }
            }
          },
          success({ eventChannel }) { eventChannel.emit("learningPhotosStart", { paths, entry }); },
          fail() { reject(new Error("无法打开照片预览，请重新选图")); }
        });
      },
      fail(error) {
        if (/cancel/i.test((error && error.errMsg) || "")) return resolve(null);
        reject(new Error(entry === "add"
          ? "暂时无法选择照片，可继续填写学习内容" : "暂时无法选择照片，请重试"));
      }
    });
  });
}

module.exports = { PHOTO_LIMIT, discardCrops, photoContext, assertPhotosAvailable, chooseLearningPhotos };
