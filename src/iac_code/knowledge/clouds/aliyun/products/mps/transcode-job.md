# 提交 MPS 转码作业

返回产品入口：[媒体处理 MPS](knowledge://clouds/aliyun/products/mps/mps.md)。

## 产品能力

`ALIYUN::MPS::TranscodeJob` 向指定管道提交转码作业。必填属性为 `Input`（map）、`OutputBucket`（string）、`Outputs`（list）、`PipelineId`（string）；官方输出属性 `JobIds` 可经 `Fn::GetAtt` 写入模板输出。字段约束见 [ALIYUN::MPS::TranscodeJob](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)。

## 操作决策

- **管道来源**（`Properties` 局部片段，占位符须替换）：
  - 复用已有管道：`{ "PipelineId": { "Ref": "<PipelineIdParam>" } }`，参数为调用方提供的真实管道 ID，也可直接写 ID 字符串。
  - 同栈新建管道：`{ "PipelineId": { "Fn::GetAtt": ["<PipelineLogicalId>", "PipelineId"] } }`，该引用形成隐式依赖，ROS 先创建管道再提交作业；管道侧判断见[管理 MPS 管道与队列](knowledge://clouds/aliyun/products/mps/pipeline.md)。
- **输入输出传参**：`Input` 与 `Outputs` 可直接内联 JSON 对象/数组，也可经 `Json` 类型参数整体 `Ref` 传入。内联前必须核实官方子字段并补齐必填项，不得照抄占位符或凭 MPS API/SDK 参数名猜测。
- **输入约束**：输入 OSS 的地域需与当前 MPS 所在地域一致；官方在媒体处理 API 语境下要求 `Input.Object` 基于 UTF-8 做 URL Encoding。该编码说明不改变 ROS 属性层级。输入对象子字段为 `Bucket`、`Location`（OSS Region）、`Object`（包含文件名在内的完整 OSS 路径），均必填，见官方[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)。
- **输出位置**：`OutputBucket` 只填 bucket 名；`OutputLocation` 表达输出 Bucket 所在 OSS Region，输出 Bucket 必须与 MPS 服务同地域。
- **输出配置**：`Outputs` 为 Output 配置对象列表（JSON 数组），最多 30 项；列表项子字段以官方 schema 与[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)为准。
- **结果获取**：需要作业结果时经 `Fn::GetAtt` 取本资源的 `JobIds`；需要管道 ID 时取管道资源的 `PipelineId`。

## 资源依赖

- 管道：已有管道或同栈 `ALIYUN::MPS::Pipeline`，经 `PipelineId` 建立依赖。
- OSS：输入对象与输出 Bucket 须事先就绪，并满足与 MPS 服务的地域匹配约束。
- 完成通知与授权经管道侧 `NotifyConfig`/`Role` 配置，不在本资源上重复设置。

## 易错边界

- `Input` 是 map，不要写成字符串；`Outputs` 是 list，不要写成单个对象。
- `Properties.Outputs`（作业输出配置列表）与模板顶层 `Outputs`（模板输出段）名称相同但层级与含义不同。
- `Fn::GetAtt` 属性名不可混用：Pipeline → `PipelineId`，TranscodeJob → `JobIds`；不要虚构官方定义未列出的输出属性。
- 未要求时不写 `OutputLocation` 等可选属性；用户明确指定的取值、模式或规格须显式写入对应属性，即使等于服务默认值。
