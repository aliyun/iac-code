# 创建与查询云手机自定义镜像

返回产品入口：[无影云手机（CloudPhone）自定义镜像](knowledge://clouds/aliyun/products/cloudphone/cloudphone.md)。

## 何时采用

- 先查询、再创建：调用方提供既有镜像 ID 时，先用 `DATASOURCE::CloudPhone::Image` 读取其 `Status`、`OsType` 等属性做创建前核对，再用 `ALIYUN::CloudPhone::Image` 从既有实例创建新镜像，最后在 `Outputs` 输出新镜像的 `ImageId`。
- 仅查询：只需读取既有镜像并输出其标识时，仅声明数据源即可，不创建镜像资源。
- 条件部署：按环境/开关决定是否创建资源或输出时，用 ROS `Condition`（如由 `Fn::Equals` 引用参数定义）门控资源与输出；`Condition` 只决定是否创建，不是镜像过滤条件，也不改变数据源按单个 `ImageId` 查询的事实。资源与输出的 `Condition` 须引用已声明的条件；引用被门控资源的输出应以同一条件门控，避免条件为假时引用未创建的资源。

## 依赖什么

- 镜像资源的前置资源是已存在的云手机实例：`InstanceId` 必填。实例在栈外时写 `{"Ref": "<实例ID参数名>"}`；同栈实例直接 `Ref` 其逻辑 ID 或用 `Fn::GetAtt` 取实例 ID 输出，形成隐式依赖。
- 数据源的前置条件是目标镜像已存在：`ImageId` 必填且是唯一查询条件，可来自参数或上游资源输出。官方 schema 未提供按名称、状态等条件做列表筛选的参数；需要列表/过滤能力时先查官方 ROS 数据源目录确认类型与字段，不得臆造过滤参数。

## 会改变配置的约束

以下仅列影响取值合法性与必填性判断的项，完整属性定义见官方资源页（https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image）：

- `ImageName`（可选，允许更新）：2~128 个英文或中文字符，必须以大小写字母或中文开头，不能以 `http://`、`https://` 开头，可包含数字、半角冒号（:）、下划线（_）、连字符（-）。`GetResourceType` 摘录对该字段有截断，完整约束以官方资源页为准。
- `Description`（可选，允许更新）：2~256 个英文或中文字符，不能以 `http://`、`https://` 开头。
- `InstanceId`（必填，不允许更新）：镜像的来源实例，创建后不能经更新改指其他实例；换源决策见[云手机镜像变更与迁移决策](knowledge://clouds/aliyun/products/cloudphone/image-change-and-migration.md)。
- 数据源 `ImageId`（必填，允许更新）：查询目标可以在原数据源上原地改指另一份已存在的镜像，不必新建数据源；这与镜像资源 `InstanceId` 不允许更新形成对照，迁移时的引用切换路径见[云手机镜像变更与迁移决策](knowledge://clouds/aliyun/products/cloudphone/image-change-and-migration.md)。
- 数据源 `RefreshOptions`（可选，允许更新）：官方 schema `AllowedValues` 为 `Always`、`Never`，默认 `Never`——更新堆栈时从不刷新数据源资源；`Always` 为更新堆栈时始终刷新数据源资源（https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image）。不写该字段即按默认 `Never` 处理；需要在栈更新时重新读取 `Usage`、`Status` 等输出就显式写 `Always`，刷新的具体时机以官方定义为准。
- 必填性以官方 ROS schema 为准：若目标环境 `GetResourceType` 返回不同必填性，或需要自定义镜像名称，则显式提供 `ImageName` 并满足上述约束；不得凭 `CreateImage` 等 API/SDK 参数或记忆推断 ROS 属性必填性。
- 两类对象的属性均为 `Properties` 顶层扁平字段，官方摘要未包含嵌套对象或列表项；不得凭字段名或 API/SDK 参数推断额外的 ROS 层级。

## 返回属性（Fn::GetAtt 合法目标）

- `ALIYUN::CloudPhone::Image`：`CreateTime`、`Description`、`ImageCategory`、`ImageId`、`ImageName`、`IsSelfShared`、`OsName`、`OsNameEn`、`OsType`、`Platform`、`Progress`、`Usage`。
- `DATASOURCE::CloudPhone::Image`：以上全部，另有 `Status`。
- 官方对关键返回值的说明：`ImageId` 镜像 ID；`ImageCategory` 镜像来源；`Usage` 镜像是否已运行在云手机实例中；`Progress` 镜像制作进度；`IsSelfShared` 是否已共享给其他用户；`OsName`/`OsNameEn` 操作系统中文/英文显示名称；`OsType` 操作系统类型；`Platform` 操作系统发行版；`CreateTime` 创建镜像的时间。其余输出的取值语义以官方文档为准，不得臆造。迁移场景如何使用 `Usage`、`Progress` 见[云手机镜像变更与迁移决策](knowledge://clouds/aliyun/products/cloudphone/image-change-and-migration.md)。

## 容易踩的坑

- 输入混淆：镜像资源必填 `InstanceId`（创建来源实例），数据源必填 `ImageId`（查询目标镜像），不可互换；不要把 `ImageId` 填进镜像资源的 `Properties`。
- `ImageId` 角色：对数据源既是必填输入，也是合法输出（返回所查询镜像的 ID）；对镜像资源只是输出，不是输入属性。
- `Status` 仅在数据源输出列表中，镜像资源没有 `Status` 输出；`Fn::GetAtt` 前按目标类型的输出列表逐项核对，不要混用两份列表，即使属性名与某个 `Properties` 字段同名，也以输出列表为准。
- `RefreshOptions` 仅属于数据源，不是镜像资源的属性。
- 以为栈更新会自动刷新数据源：`RefreshOptions` 默认 `Never`，更新堆栈时不刷新数据源资源；要在更新时重新读取镜像状态须显式写 `Always`。
- `ImageName`、`Description` 的长度与字符约束只适用于镜像资源的输入属性；数据源的同名项是输出属性，不存在输入约束。
- 该数据源按单个 `ImageId` 查询，不是按状态/名称“列出可用镜像”的列表数据源；需要列表/过滤时另行确认官方 schema。

## 最短局部片段

尖括号为占位符，非完整模板；可运行示例见官方资源文档的示例章节。

数据源声明：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudPhone::Image",
    "Properties": { "ImageId": { "Ref": "<镜像ID参数名>" } }
  }
}
```

镜像资源声明（仅必填属性）：

```json
{
  "<镜像资源逻辑ID>": {
    "Type": "ALIYUN::CloudPhone::Image",
    "Properties": { "InstanceId": { "Ref": "<实例ID参数名>" } }
  }
}
```

读取输出：

```json
{ "Fn::GetAtt": ["<镜像资源逻辑ID>", "ImageId"] }
```

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "Status"] }
```
