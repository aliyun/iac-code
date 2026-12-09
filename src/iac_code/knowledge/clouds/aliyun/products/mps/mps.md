# 媒体处理 MPS

阿里云媒体处理（ApsaraVideo Media Processing，原 MTS）用于把多媒体数据转码为适合全平台播放的格式，并基于多模态分析提供智能审核、内容理解与智能编辑（[产品简介](https://help.aliyun.com/zh/mps/)）。在 ROS 原生模板中，`ALIYUN::MPS::Pipeline` 创建管道（队列），`ALIYUN::MPS::TranscodeJob` 向指定管道提交转码作业；两者通过 `PipelineId` 关联。

## 核心选型

- **复用已有管道还是同栈新建**：长期固定、多模板共享的管道通常复用，不声明 Pipeline，由调用方提供管道 ID；需要随栈创建、修改或回收队列时同栈声明 Pipeline，作业用 `Fn::GetAtt` 取 `PipelineId` 形成依赖。写法见[提交 MPS 转码作业](knowledge://clouds/aliyun/products/mps/transcode-job.md)，管道侧判断见[管理 MPS 管道与队列](knowledge://clouds/aliyun/products/mps/pipeline.md)。
- **管道能力按需启用**：`Speed`/`SpeedLevel` 选择管道类型与级别，`State` 控制开启/暂停，`NotifyConfig`/`Role` 对接通知与授权；未要求时不主动补齐可选属性。判断条件见[管理 MPS 管道与队列](knowledge://clouds/aliyun/products/mps/pipeline.md)。
- **输入输出传参**：`Input`/`Outputs` 结构复杂或由调用方决定时，用 `Json` 参数整体 `Ref` 传入；内联前必须核实官方子字段。见[提交 MPS 转码作业](knowledge://clouds/aliyun/products/mps/transcode-job.md)。

## 关键约束

- 必填集合：Pipeline 仅 `Name`；TranscodeJob 为 `Input`、`OutputBucket`、`Outputs`、`PipelineId`。`Outputs` 最多 30 项，`Name` 最长 128 字节。
- 地域：输入 OSS 需与当前 MPS 地域一致；输出 Bucket 也须与 MPS 服务同地域，`OutputBucket` 只填 bucket 名，地域由 `OutputLocation` 表达。
- 编码：官方在媒体处理 API 语境下要求 `Input.Object` 基于 UTF-8 做 URL Encoding；该说明不改变 ROS 属性层级。
- 输出属性：Pipeline → `PipelineId`，TranscodeJob → `JobIds`，均经 `Fn::GetAtt` 获取，不可混用或虚构。

## 查证与边界

1. 字段级核实用 ROS `GetResourceType` 查询目标资源 schema，每个资源类型查一次即可覆盖全部属性；未展开或截断的子字段、配套关系先查官方资源页，不凭 API/SDK 参数名推断 ROS 层级。
2. 元数据瞬时不可用时短暂等待后原样重试同一调用一次；仍失败则如实说明并改用本地官方摘要。确认离线后不反复重试网络搜索。
3. 本页与专题仅支撑模板生成和离线校验，不代表云端库存、权限、部署结果或运行时健康已验证。

官方资源定义：[Pipeline](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)、[TranscodeJob](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)。
