# 媒资注册与分类挂接

本专题属于产品入口[智能媒体服务（ICE）ROS 资源参考](knowledge://clouds/aliyun/products/ice/ice.md)，适用于以 `ALIYUN::ICE::MediaInfo` 将其他服务中的媒资注册到 IMS 并挂接分类。分类的更新边界与迁移决策见[媒资分类的配置迁移与既有分类保护](knowledge://clouds/aliyun/products/ice/category-migration.md)。结论仅支撑模板生成与离线校验，不代表云端注册结果。

## 何时采用与依赖

- 只注册、不创建媒资文件：媒资本体存放在其他服务（如 OSS），`InputURL` 由参数或上游资源输出传入；源媒资存在性与 URL 可达性不属于离线校验范围。
- `InputURL`（string，必填）：官方属性表标注不允许更新，一经注册不可更改，并与 IMS 的 mediaId 绑定。常见地址示例：OSS 的 `http(s)://example-bucket.oss-cn-shanghai.aliyuncs.com/example.mp4` 与 `oss://example-bucket/example.mp4`（后者默认 OSS region 与服务接入区域一致），以及点播 VOD 媒资地址（`vod://` 前缀）；完整格式定义以官方文档为准。需要换源文件时评估重新注册，不要原地改 `InputURL`。
- 挂接分类：`CateId`（integer，可选）引用分类的 `CateId` 输出 `{"Fn::GetAtt": ["<分类逻辑ID>", "CateId"]}`，同时形成隐式创建顺序（先分类、后媒资），通常无需 `DependsOn`；复用既有分类时直接填其 `CateId`。官方属性表标注 `CateId` 允许更新，挂接可经栈更新改指其他分类；分类改父级、改类型或被替换时，媒资挂接不会自动迁移，决策见迁移专题。
- 本资源的可用输出集合见产品入口；`InputURL`、`Title` 等输入属性不可作为 `Fn::GetAtt` 目标，不要引用官方文档未列出的输出属性。

## 注册与覆盖决策

- `Overwrite`（boolean，默认 `false`）控制是否覆盖以同一 URL 已注册的媒资，且不允许更新，只能在注册时决定。官方属性表未说明取 `true` 时旧媒资 ID 与其下游引用如何处置，完整语义查官方文档或 `GetResourceType`；同一 URL 重复注册前先决定覆盖还是保留原媒资 ID，不得断言旧媒资的处置结果。
- `ReferenceId` 自定义 ID 长 6–64 个字符（官方按字符计，与本资源多数按字节计的长度约束不同），仅含字母、数字、连字符（-）、下划线（_），官方还要求该 ID 在用户维度唯一：跨栈、跨批次注册前先规划取值避免重复；重复取值时的云端处置结果未经核实，不得断言。
- `RegisterConfig` 是 string（不是嵌套对象）：默认自动生成雪碧图与截图，把其内部配置键 `NeedSprite`、`NeedSnapshot` 分别设为 `false` 可关闭对应生成；两者都不是顶层 ROS 属性，完整内部结构以官方文档为准。
- `WorkflowId`（string，可选）关联已有工作流；`UserData` 是 map，可设自定义回调 URL，具体键名以官方文档为准。
- 注册后的更新边界（官方属性表）：`CateId` 与元数据类属性 `Title`、`Description`、`CoverURL`、`MediaTags`、`ReferenceId`、`UserData` 允许更新，可经栈更新原地调整；`InputURL`、`MediaType`、`BusinessType`、`Overwrite`、`RegisterConfig`、`SmartTagTemplateId`、`WorkflowId` 不允许更新，注册时即定型。要换源文件、改媒资类型或改注册配置时，按迁移专题同样的顺序先用更改集预览或 `GetResourceType` 核实 ROS 的处理方式，再决定重新注册还是替换，不凭「不允许更新」断言必然替换或必然失败。

## 属性形态与约束核对

- 形态易错：`MediaTags` 的 ROS 类型是 list（列表项为标签字符串），官方描述沿用了 API 层「多个标签以半角逗号分隔」的说法，不构成把 ROS 属性写成逗号分隔字符串的依据；`UserData` 是 map；`RegisterConfig` 是 string。
- 长度约束按属性分别核对：`CoverURL` 128 字节、`Description` 1024 字节、`UserData` 1024 字节，均按 UTF-8 字节计；`ReferenceId` 按字符计；`Title` 的 schema 长度上限为 128，计量单位在离线摘录中截断、官方属性表未展开，使用前查官方 schema；`MediaTags` 最多 16 项、单项最长 32 字节。`Title` 不指定时按日期自动生成默认标题。
- 取值选择（下列为官方 schema 给出的 AllowedValues，能力描述截断处需查官方完整定义）：`BusinessType` 为 `subtitles`、`watermark`、`opening`、`ending`、`general`（摘录未标注默认值，勿假定）；`MediaType` 为 `image`、`video`、`audio`、`text`，官方建议按业务指定；`SmartTagTemplateId` 列出 `S00000101-300080`（支持自然语言处理的系统模板）、`S00000103-000001`、`S00000103-000002`，各模板能力描述截断，选择前核对。
- ICE 底层注册 API/SDK 的入参集合与 ROS 资源属性集合不一致，不得凭 API 参数名推断 `Properties` 或输出属性。本页未列出或摘录截断的字段先查 ROS `GetResourceType` 或官方资源文档，仍无法确认就在交付说明中注明，不写入未经证实的取值。

## 输出与查询边界

- 创建型资源的可用输出集合见产品入口；只读查询用 [GetMediaInfo](https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getmediainfo)（按 `MediaId` 或 `InputURL` 查询，返回含 `CateId`、`CateName`、`Title` 等的媒资信息），其返回字段集合与 ROS GetAtt 输出不同，不要把查询字段当作 GetAtt 目标。
- 输出引用按调用方明确要求填写，不用输入参数替代返回值，不追加未要求的输出字段。

## 最短局部片段

置于 `Resources` 下，占位符替换为调用方指定的名称：

```json
"<MediaInfoLogicalId>": {
  "Type": "ALIYUN::ICE::MediaInfo",
  "Properties": {
    "InputURL": { "Ref": "<InputURLParam>" },
    "CateId": { "Fn::GetAtt": ["<CategoryLogicalId>", "CateId"] }
  }
}
```

对应媒资 ID 的输出值为 `{"Fn::GetAtt": ["<MediaInfoLogicalId>", "MediaId"]}`。片段只写必填与分类挂接，其他可选属性按调用方要求补充；仅说明结构与离线校验，不代表云端注册结果。

## 官方来源

- `ALIYUN::ICE::MediaInfo`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo
- GetMediaInfo（只读查询）：https://help.aliyun.com/zh/ims/developer-reference/api-ice-2020-11-09-getmediainfo
- `ALIYUN::ICE::Category`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category
