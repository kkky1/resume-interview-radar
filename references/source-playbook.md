# 面经采集 Playbook

这份参考只讲“怎么收素材”，不讲最终怎么出题。

## 目标

为候选人的目标公司 / 岗位建立一份可用的面经语料，而不是盲目抓一堆网页。

优先收这几类信息：
- 公司名
- 岗位方向
- 面试轮次
- 面试官高频追问
- 被反复提到的知识点
- 与候选人简历高度相关的技术栈

## 推荐目录结构

```text
./work/
  resume-profile.json
  interview-corpus.json
./raw-interviews/
  xhs-search-byte-backend.json
  xhs-note-byte-round1.json
  nowcoder-byte-backend.md
  blog-byte-backend.txt
```

不要把这些文件写进 skill 目录。

## v2 推荐入口

先跑：

```bash
python /path/to/resume-interview-radar/scripts/plan_collection_queries.py ./work/resume-profile.json -o ./work/collection-plan.md --company 字节跳动 --role 后端
```

让脚本先根据简历生成一版检索计划，再执行采集。

## 小红书：优先使用 redbook

`redbook` 很适合拿到公开的小红书面经内容，尤其是：
- 搜索 `公司 + 岗位 + 面经`
- 读取笔记正文
- 结合评论区看追问风格

推荐流程：

```bash
redbook whoami
redbook search "字节跳动 后端 面经" --sort popular --json > ./raw-interviews/xhs-search-byte-backend.json
```

对价值高的结果继续：

```bash
redbook read "<fresh-xhs-url-with-xsec-token>" --json > ./raw-interviews/xhs-note-byte-round1.json
redbook comments "<fresh-xhs-url-with-xsec-token>" --json > ./raw-interviews/xhs-comments-byte-round1.json
```

### redbook 使用注意

- 先 `search`，再 `read`。
- 如果 URL 没有新鲜 `xsec_token`，`read` 可能拿不到正文。
- 依赖 Chrome 登录态和 Cookie。
- Windows 上如果 cookie 自动读取失败，通常需要先关闭 Chrome 或手动提供 cookie。
- 这是非官方接口；失败时退化为用户导出文本，不要死磕。

## 牛客：优先公开内容或用户导出

牛客上的面经更偏“轮次 + 题目流水账”，对出题很有价值。

推荐方式：
- 用户直接提供公开链接
- 用户把页面内容复制成 Markdown / 文本
- 用户导出自己的收藏或整理稿

如果页面公开可访问，可以把正文保存到：
- `.md`
- `.txt`
- `.json`

如果需要登录、验证码、权限墙：
- 不要绕过
- 让用户粘贴内容
- 继续后续归一化和提问流程

## 其他公开来源

可以补这些来源：
- 博客园
- CSDN
- 知乎公开回答
- 微信公众号转载稿
- GitHub 面经仓库

用途主要是补：
- 轮次结构
- 常考八股
- 行为题风格
- 系统设计题方向

## 采集策略

先缩小范围：
- 公司
- 岗位
- 年限
- 实习 / 校招 / 社招

例如：
- `腾讯 后端 实习 面经`
- `阿里 前端 校招 面经`
- `美团 算法 社招 面经`

尽量做到每次采集都能回答这三个问题：
1. 这份语料对应哪个目标公司 / 岗位？
2. 这份语料里最值得保留的 5 个追问是什么？
3. 这些问题和候选人简历的哪个项目最相关？

## 何时停止采集

满足下面任一条件就可以停止继续抓：
- 同一公司 / 岗位已经出现明显重复
- 高频知识点已经稳定收敛
- 已经足够覆盖候选人简历里的核心项目
- 新增语料只是在重复已有题目

一般来说，质量高的 8 到 20 篇语料比 100 篇杂乱语料更有用。

采集完成后立刻运行：

```bash
python /path/to/resume-interview-radar/scripts/normalize_interview_corpus.py ./raw-interviews -o ./work/interview-corpus.json --company 字节跳动 --role 后端
```

v2 归一化结果除了 `documents[]`，还会给出：
- `question_bank[]`
- `stats.hot_topics`
- `stats.type_distribution`
- `stats.round_distribution`
