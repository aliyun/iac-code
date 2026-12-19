# 复用与查询已有 SAE 命名空间

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。

## 何时采用

- 目标命名空间已在栈外存在（含每个地域自带的默认命名空间，见[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)），模板只需读取其标识、网络或运行详情：直接声明 `DATASOURCE::SAE::Namespace`，查询条件由参数或已知值传入。
- 同栈先用 `ALIYUN::SAE::Namespace` 创建、再读取详情：创建资源仅输出 `NamespaceId`，VPC、应用数、发布单状态等要靠数据源补齐。新建本身的约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- 迁入栈前需要批量盘点多个命名空间，而不是定位单个对象：改用 `DATASOURCE::SAE::Namespaces`，输出边界与逐项分流见[存量 SAE 命名空间批量盘点与迁入分流](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。

数据源只查询、不创建资源，也不把已有命名空间纳入栈的生命周期；查询依赖目标命名空间已存在。若不止查询、还要把已有命名空间改为栈统一管理，先看[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的三选一决策。

## 查询定位

依据 [DATASOURCE::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)，数据源**没有必填属性**：官方定义中三个查询属性的「必须」列均为「否」，且都是顶层字符串。该结论已对照官方定义核实，声明数据源时按需传入定位条件即可，不存在其他必须补齐的必填项：

- `NameSpaceShortId`：短版命名空间 ID，官方推荐用法。不带地域前缀，不超过 20 个字符，仅允许小写英文字母和数字。注意拼写是 `NameSpace`（S 大写）。
- `NamespaceId`：完整命名空间 ID。与 `NameSpaceShortId` 能否同时传入及优先级，现有摘录未覆盖，需要时查官方资源定义或 `GetResourceType`，不臆造规则。`NamespaceId` 既是查询属性也是输出属性名，按上下文区分。
- `RefreshOptions`：资源栈更新时数据源的刷新策略。资源 schema 的 `AllowedValues` 为 `Always`、`Never`：`Never` 表示更新栈时不刷新数据源，`Always` 表示重新查询。官方定义明确默认值为 `Never`（更新栈时不刷新）；希望栈更新时拿到最新网络/发布单详情，显式设置 `Always`。该枚举约束资源属性取值；是否在参数上写 `AllowedValues`，另按调用方是否明确指定该输入的取值限制判断，见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。把输出用作迁入或替换前前置检查时，何时沿用、刷新或重查见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。

## 同栈创建后查询的接线

把数据源的 `Properties.NamespaceId` 设为创建资源的输出引用，既传入标识，又建立先创建后查询的隐式依赖：

```json
{
  "Type": "DATASOURCE::SAE::Namespace",
  "Properties": {
    "NamespaceId": {"Fn::GetAtt": ["<创建资源逻辑ID>", "NamespaceId"]}
  }
}
```

- `Fn::GetAtt` 的属性名必须取自目标资源的可用输出列表；创建资源这里只能用 `NamespaceId`。
- 资源间没有直接引用时，用 `DependsOn` 显式声明依赖，见 [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)。
- 需要暴露查询结果时，从数据源输出取值，例如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}`。

## 可用输出属性

以下是[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)的完整 `Fn::GetAtt` 输出列表（共 19 项，已对照官方页面与 `GetResourceType` 摘要核实）；字段含义与类型以官方定义为准：

- 标识与归属：`NamespaceId`、`NamespaceName`、`NameSpaceShortId`、`BelongRegion`、`TenantId`、`UserId`
- 网络：`VpcId`、`VpcName`、`VSwitchId`、`VSwitchName`、`SecurityGroupId`
- 应用与变更：`AppCount`、`JumpServerAppId`、`JumpServerIp`、`LastChangeOrderId`、`LastChangeOrderRunning`、`LastChangeOrderStatus`
- 其他：`Description`、`NotificationExpired`

这些详情字段仅属于数据源输出；对 `ALIYUN::SAE::Namespace` 使用它们无效。调用方按业务语义（网络、应用个数、发布单状态等）指定要读取的详情时，在本列表内按语义定位官方属性名后用 `Fn::GetAtt` 取值；列表外的属性不臆造，也不用 `Ref` 资源本身或输入参数替代返回值。

发布单三个输出（`LastChangeOrderRunning`、`LastChangeOrderStatus`、`LastChangeOrderId`）的判读顺序与易错点见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。

## 按环境条件化查询

需要按环境控制是否执行查询时：

- 声明 `String` 选择参数，用 `AllowedValues` 列出环境值，取值由调用方提供。
- 在 `Conditions` 中为每个环境值声明一个条件：`Fn::Equals` 第一操作数为 `{"Ref": "<选择参数名>"}`，第二操作数为对应环境字面值。
- 数据源资源与其输出通过 `"Condition": "<条件名>"` 绑定同一条件，避免条件关闭时输出引用未创建的资源。

最短局部片段：

```json
"Conditions": {
  "IsProduction": {
    "Fn::Equals": [{"Ref": "Environment"}, "prod"]
  }
}
```

条件与函数的通用语义见 [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 易错边界

- 拼写：短 ID 属性与输出都是 `NameSpaceShortId`（S 大写）；`NamespaceId`、`NamespaceName` 的 s 小写。属性名逐字匹配官方定义，不要自行“纠正”拼写。
- 数据源查询属性全部可选，不代表可以不传任何定位条件就期望命中特定命名空间；定位单个命名空间时传入官方推荐的短 ID 或完整 ID。
- 期望数据源“顺手创建”或纳管已有命名空间：它只读；存量命名空间改由栈管理须先按[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)核实导入支持并配置删除保护，不要用创建资源接管已有 ID。
- 目标命名空间不存在时查询无法命中，先确认标识与地域归属（可用输出 `BelongRegion` 核对）。
- 栈更新后读到旧详情：检查 `RefreshOptions` 是否让数据源在更新时重新查询；迁入或替换前的重查要求见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- 把查询成功或「没有运行中发布单」当作最近一次发布成功：运行中与最近结果分开判读，见[SAE 命名空间常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。
- 参数名与属性名混淆、约束加错输入、重复默认参数或输出引用越界：按[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)逐项检查。
