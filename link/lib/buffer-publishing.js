const API = "https://api.buffer.com";

async function request(query, variables) {
  const response = await fetch(API, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${process.env.BUFFER_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query, variables }),
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok) throw new Error(`Buffer trả về HTTP ${response.status}.`);
  const { data, errors } = await response.json();
  if (errors?.length || !data) throw new Error("Buffer không trả kết quả GraphQL hợp lệ.");
  return data;
}

export async function checkYoutubeChannel(channelId) {
  const { channel } = await request(`query ProductionChannel($id: ChannelId!) {
    channel(input: { id: $id }) { id service isQueuePaused }
  }`, { id: channelId });
  if (channel?.id !== channelId || channel.service?.toLowerCase() !== "youtube") {
    throw new Error("ID Buffer không trỏ đến một kênh YouTube.");
  }
  if (channel.isQueuePaused) throw new Error("Hàng chờ YouTube đang tạm dừng trên Buffer.");
}

export async function createYoutubeSchedule({ channelId, dueAt, title, caption, videoUrl }) {
  const { createPost } = await request(`mutation ScheduleShort($input: CreatePostInput!) {
    createPost(input: $input) {
      __typename
      ... on PostActionSuccess { post { id status dueAt schedulingType } }
      ... on MutationError { message }
    }
  }`, { input: {
    channelId,
    dueAt,
    text: caption,
    mode: "customScheduled",
    schedulingType: "automatic",
    saveToDraft: false,
    needsApproval: false,
    metadata: { youtube: { type: "short", title, categoryId: "24", madeForKids: false } },
    assets: [{ video: { url: videoUrl } }],
  } });

  if (createPost?.__typename === "MutationError") {
    const message = createPost.message?.replace(/https?:\/\/\S+/g, "[URL]").slice(0, 400);
    return { rejected: message || "Buffer từ chối lịch đăng." };
  }
  const post = createPost?.post;
  if (!post?.id) throw new Error("Buffer chưa xác nhận mã bài đăng.");
  return post;
}
