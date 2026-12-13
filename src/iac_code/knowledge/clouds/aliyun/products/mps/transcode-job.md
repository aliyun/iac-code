# MPS 转码作业提交与排查

返回[媒体处理 MPS 产品入口](knowledge://clouds/aliyun/products/mps/mps.md)。本页面向 `ALIYUN::MPS::TranscodeJob` 的输入、输出、管道引用、结果输出和故障排查；字段级 schema 以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)为准。

## 何时采用

- 已经或即将有可用管道，且需要把输入 OSS 对象转码为一个或多个输出对象时，采用 `ALIYUN::MPS::TranscodeJob`。它负责提交作业，不负责创建或调整管道。
- 必填决策项是输入配置 `Input`（map）、输出 Bucket 名 `OutputBucket`（string）、输出配置列表 `Outputs`（list）、管道 ID `PipelineId`（string）；`OutputLocation`（string）可选，用于表达输出 Bucket 所在 OSS 地域；是否填写按资源定义与地域部署要求判断，不要仅为“字段完整”而默认补齐。模板需要作业 ID 时用 `{"Fn::GetAtt": ["<JobLogicalId>", "JobIds"]}`。
- `Input` 与 `Outputs` 可直接写 JSON 对象/数组，也可整体经 `Ref` 引用 `Json` 参数；两种传递方式满足同一套嵌套字段与编码约束，不能因为参数类型是 `Json` 就跳过官方 schema 核对。内联展开时先核对字段名与层级，不要按 MPS API/SDK 参数名猜测 ROS 结构。
- 需要改变输入、输出、模板或所属管道时，不能依赖原地更新；官方资源定义将转码作业属性均标记为不可更新，应按新建作业或替换资源处理，并评估重复转码成本与输出覆盖影响（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。

## 输入决策

- `Input` 是配置对象，不是字符串 URL。必填子字段为 `Bucket`、`Location`、`Object`：`Bucket` 是输入文件所在 OSS Bucket，`Location` 是该 Bucket 所在数据中心（OSS Region），`Object` 是包含文件名在内的完整 OSS ObjectKey，并须按 UTF-8 做 URL Encoding；不要用 Bucket 名称拼接 URL 代替 ObjectKey（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 源文件为 ADPCM 或 PCM 格式时，`Audio` 与 `Container` 为必填；其他格式按需配置。OSS Bucket 配置防盗链白名单时必须填写 `Referer`，未设置防盗链则不要为了“完整”而添加（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 输入 OSS 与 MPS 服务存在地域匹配要求；官方 ROS 摘录中该规则被截断，提交前以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)与[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)核对，不要用 Bucket 名称反推地域。

## 输出与模板决策

- `Outputs` 是 Output 对象列表（JSON 数组），最多 30 项；不要写成单个对象。每个输出至少包含 `OutputObject`（含文件名和扩展名的完整输出路径）与 `TemplateId`；除 M3U8 文件外，输出文件名需要带扩展名。多路输出逐项核对子字段（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)、[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- `OutputBucket` 只写 Bucket 名称，输出地域由 `OutputLocation` 表达；输出 Bucket 必须与 MPS 服务同地域。跨地域需求应调整 Bucket/服务地域或输出目标，而不是把地域拼进 Bucket 名称或输出路径（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 优先选择可用且满足编码需求的系统预置模板；不满足时再创建或引用自定义模板。引用前确认 `TemplateId` 在目标地域和账号下可用，避免提交后因模板不可用失败（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- 输出路径与输入路径相同且文件不同名时，不会覆盖源文件；同名是否覆盖由 OSS 配置决定，配置为禁止覆盖时同名输出会在写入时失败。建议输出不与源文件同名，需要批量命名时可使用官方占位符，常见示例为 `{ObjectPrefix}`、`{FileName}`、`{ExtName}`；占位符路径同样要按 URL Encoding 规则处理（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)、[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。

## 管道引用与结果输出

- 复用已有管道时，`PipelineId` 使用调用方提供的真实管道 ID，通常经 `Ref` 引用 String 参数；同栈新建管道时使用 `{"Fn::GetAtt": ["<管道资源逻辑 ID>", "PipelineId"]}`，让 ROS 先创建管道再提交作业。第一个元素必须是模板中实际声明、调用方指定的管道逻辑 ID，不要默认写类型短名 `Pipeline`（[Fn::GetAtt](https://help.aliyun.com/zh/ros/user-guide/function-getatt)）。管道状态、速度、通知与配额判断见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)。
- 作业执行是异步过程：模板输出 `JobIds` 只表示可获取提交的作业 ID，不等于转码完成或输出对象已生成；需要完成状态时按官方作业查询方式跟踪或消费 MNS 通知。
- `Properties.Outputs` 是作业输出配置列表，模板顶层 `Outputs` 是模板输出段；二者名称相同但层级与含义不同。需要暴露作业 ID 时，把 `JobIds` 写入模板输出。

## 排查顺序

1. 先核对 `PipelineId` 是真实管道 ID 或同栈 `Fn::GetAtt` 引用，管道未暂停且配额未耗尽。
2. 再核对输入：`Bucket`、`Location`、`Object` 层级正确，`Object` 已 URL 编码，ADPCM/PCM 的 `Audio`/`Container` 与防盗链 `Referer` 条件已满足。
3. 然后核对输出：Bucket 与 MPS 同地域，`Outputs` 为不超过 30 项的列表，输出对象路径、扩展名、模板 ID 和同名覆盖策略符合预期。
4. 最后按 `JobIds` 查询作业状态或消费 MNS 通知；错误信息指向地域、权限、模板或配额时，回到对应前提修正，不要盲目重复提交同名输出。

## 官方资料

- [`ALIYUN::MPS::TranscodeJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)
- [MPS 参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)
- [MPS 普通转码](https://help.aliyun.com/zh/mps/media-transcoding)
- [SubmitJobs API](https://help.aliyun.com/zh/mps/developer-reference/api-mts-2014-06-18-submitjobs)
