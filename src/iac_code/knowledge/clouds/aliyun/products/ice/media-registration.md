# 注册外部媒资到智能媒体服务

本文整理使用 `ALIYUN::ICE::MediaInfo` 把其他服务中的既有媒资注册到 IMS 的产品决策。该资源注册 URL 并返回 `MediaId`，不上传文件，也不替代源服务中的存储管理。

## 何时采用

- 媒资文件已存在于其他服务，业务需要取得可引用的 `MediaId`、挂接分类、补充元数据或触发注册后处理时，采用 `ALIYUN::ICE::MediaInfo`。
- 文件尚不存在、需要上传、转码或更换文件内容时，不使用该资源完成这些操作；先由上游存储或媒体服务处理，再把可访问 URL 传给 `InputURL`。
- 注册生命周期需要随本栈管理时同栈声明；已有注册且业务要求复用时，先核对官方文档中的 URL 关联和覆盖语义，再决定是否启用覆盖能力。
- 只做最小注册时仅需 `InputURL`；分类、元数据、智能标签、回调和工作流都是可选能力，应按业务目标选择，不是注册前提。

## 能力与依赖

- `InputURL` 为 string 且必填，指向其他服务中的媒资。官方说明该 URL 与 IMS 媒资 ID 关联且不可修改；完整修改条件和 URL 支持范围以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo)为准。
- `CateId` 为 integer、可选，用于关联媒资分类。同栈分类可引用 `ALIYUN::ICE::Category` 的 `CateId`；复用既有分类时由调用方传入 ID。分类选择和层级边界见[建立媒资分类体系](knowledge://clouds/aliyun/products/ice/category-management.md)。
- `BusinessType` 与 `MediaType` 均为可选。官方摘要列出的 `BusinessType` 取值包括 `subtitles`、`watermark`、`opening`、`ending`、`general`；`MediaType` 取值包括 `image`、`video`、`audio`、`text`。官方建议按业务需要指定 `MediaType`；未确认默认值时不要自行假定。
- 元数据约束：`Title` 最长 128 字节，未指定时官方说明会按日期自动生成默认标题；`Description` 最长 1024 字节；`CoverURL` 最长 128 字节；上述均要求 UTF-8 编码。`MediaTags` 是 list，最多 16 项，官方摘要还给出单个标签最长 32 字节。
- `RegisterConfig` 为 string，不是嵌套对象。官方摘要说明默认会为媒资生成雪碧图，内部配置键 `NeedSprite` 设为 `false` 可关闭；完整内部结构以官方文档为准。
- `SmartTagTemplateId` 可选，官方摘要列出的取值包括 `S00000101-300080`、`S00000103-000001`、`S00000103-000002`；各模板能力差异未完整展开。`WorkflowId` 为可选 string；填写前确认目标工作流 ID 及其适用性，工作流设计和有效性不在本页推断。
- `Overwrite` 为 boolean、默认 `false`，用于控制是否覆盖已用相同 URL 注册的媒资；`true` 分支的完整语义官方摘要未展开，启用前必须核对官方文档。
- `ReferenceId` 为自定义 ID，官方摘要约束为 6–64 个字符，仅含字母、数字、连字符（-）和下划线（_）；附加要求截断。它不是 `MediaId` 输出。
- `UserData` 为 map，可指定自定义回调 URL；官方摘要给出最长 1024 字节并要求 UTF-8 编码，具体键名以官方文档为准。
- 可作为 `Fn::GetAtt` 目标的返回属性只有 `MediaId`。

## 操作决策

- 同栈创建分类并注册媒资时，`CateId` 引用分类资源的 `CateId`，由属性引用表达先分类、后注册的顺序；复用既有分类时传入调用方提供的 ID，并确认分类类型与媒资用途匹配。
- 只填写会改变业务结果的元数据和处理字段。分类、业务类型、媒体类型、工作流、智能标签和覆盖能力都按业务结果决定；不要为了“字段完整”而补齐可选默认值。
- 同一 URL 可能重复注册时，先确认业务是否允许覆盖，再评估 `Overwrite=true`。官方摘要未给出完整覆盖后果，不能把默认 `false` 解释为“永不覆盖任何内容”。
- 需要回调、工作流或智能标签时，分别核对 `UserData`、`WorkflowId`、`SmartTagTemplateId` 的官方完整定义；模板只传递 ID 或配置，不保证目标工作流和模板有效。
- 需要禁用默认雪碧图时，在 `RegisterConfig` 内容中设置 `NeedSprite` 为 `false`；不要把它写成顶层 ROS 属性。

## 易错边界

- ICE 底层 API/SDK、控制台或旧模板中的参数不能直接当作 ROS 资源 `Properties`；不要凭参数名新增属性，也不要把 API 中“多个标签以逗号分隔”的表述移植成 ROS 字符串。
- `MediaTags` 是 list，`UserData` 是 map，`RegisterConfig` 是 string；不要因名称相近而统一成对象、数组或逗号分隔字符串。
- `MediaInfo` 只能输出 `MediaId`；引用 `InputURL`、`Title`、`ReferenceId` 等输入字段作为 `Fn::GetAtt` 属性无效。
- 源媒资 URL 的存在性、权限和可达性由上游资源或调用方保障；云端注册是否成功需由实际部署和运行结果确认。
- 本页未覆盖或摘要截断的字段，先查[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo)或 ROS `GetResourceType`，仍无法确认时保留待核实状态。

## 来源

- [`ALIYUN::ICE::MediaInfo` 官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo)
- 分类组织与复用决策：[建立媒资分类体系](knowledge://clouds/aliyun/products/ice/category-management.md)
- 产品职责与组合选择：[智能媒体服务（ICE）产品入口](knowledge://clouds/aliyun/products/ice/ice.md)
