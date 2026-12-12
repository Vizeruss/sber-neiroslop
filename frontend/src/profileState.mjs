export const DEFAULT_PROFILE = "hr_director";

export const profileOf = (item) => item?.profile || DEFAULT_PROFILE;

export const itemsForProfile = (items, profile) =>
  (Array.isArray(items) ? items : []).filter(
    (item) => profileOf(item) === profile,
  );

export const withProfile = (item, profile) => ({
  ...item,
  profile,
});

export const isProfileRequestCurrent = (requestProfile, currentProfile) =>
  requestProfile === currentProfile;
