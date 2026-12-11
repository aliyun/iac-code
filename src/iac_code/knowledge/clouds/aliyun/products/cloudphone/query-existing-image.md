# 查询已有云手机镜像

## 何时采用

只需读取某个已有镜像的元数据或状态（如创建前核对、输出参考）、不创建任何资源时，声明 `DATASOURCE::CloudPhone::Image`。它是只读查询；要从实例生成新镜像见[从云手机实例创建自定义镜像](knowledge://clouds/aliyun/products/cloudphone/create-image-from-instance.md)。

- 仅查询变体：只需读取既有镜像并输出其标识/属性时，可仅声明本数据源，输出用 `{"Fn::GetAtt": ["<数据源逻辑ID>", "ImageId"]}`。
- 先查询、再创建、后输出：先用数据源读取既有镜像的 `Status`、`OsType` 等作创建前核对，再声明 `ALIYUN::CloudPhone::Image` 从实例创建新镜像，最后输出新镜像 `ImageId`。数据源不是创建来源，两者可独立存在。

## 查询输入与刷新策略

以下均为 `Properties` 顶层字段（官方摘要无嵌套配置对象或列表项）。

- `ImageId`（string，必填）：唯一查询条件，必须指向已存在的镜像，可来自调用方参数或上游资源输出。
- `RefreshOptions`（string，可选）：堆栈更新时数据源的刷新策略，官方 schema `AllowedValues` 为 `Always`、`Never`。官方摘录确认 `Never` 表示堆栈更新时不刷新数据源；`Always` 的精确语义与默认值摘录未完整给出，以[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image)为准。仅在需要控制堆栈更新时的刷新行为时写入。

## 条件化读取

- 按环境/开关决定是否执行本次查询时，数据源资源与引用它的输出用同一 `Condition` 门控：条件为假时数据源不创建，也不能引用其输出。`Condition` 只决定资源是否创建，不是镜像过滤条件，也不改变本数据源按单个 `ImageId` 查询的事实。

## 输出与状态读取

可用输出属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`Description`、`ImageCategory`、`ImageId`、`ImageName`、`IsSelfShared`、`OsName`、`OsNameEn`、`OsType`、`Platform`、`Progress`、`Status`、`Usage`。

- `ImageId` 对本数据源既是必填输入，也是合法输出（返回所查询镜像的 ID）。
- `Status` 从本数据源读取；跨类型输出差异与同名属性的约束归属见主入口“关键约束与易错边界”。
- 输出属性的语义以官方文档为准。

最短局部片段（尖括号为占位符，非完整模板）：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudPhone::Image",
    "Properties": { "ImageId": { "Ref": "<镜像ID参数名>" } }
  }
}
```

读取所查询镜像的状态：

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "Status"] }
```

官方定义（属性、约束与输出的完整来源）：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image
