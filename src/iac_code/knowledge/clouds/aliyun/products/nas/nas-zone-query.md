# NAS 可用区查询（ROS）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `DATASOURCE::NAS::Zones` 的查询条件、环境开关、输出属性与静态校验。适用于在创建或调整文件系统前，按目标文件系统类型确认地域内可用区，或将可用区列表用于展示、选型和后续引用。

## 何时采用

- 需要按文件系统类型查询 NAS 支持的可用区，而不是凭经验写死可用区或地域。
- 需要把可用区列表输出给调用方展示，或作为后续选型、交换机与挂载点决策的输入。
- 需求要求按给定环境条件决定是否执行查询并返回结果时，用环境开关控制数据源与输出。
- 只需要查询，不需要创建云资源；`DATASOURCE::NAS::Zones` 是数据源资源，不部署 NAS 实例。需要创建文件系统、挂载点、权限或文件集时，改用对应 `ALIYUN::NAS::*` 资源，入口见主参考。

依赖条件：目标地域、账号权限与查询时的产品支持范围；若按文件系统类型查询，还需要任务给定的类型值。结果随地域、账号与时间变化，不能当作静态枚举。

## 查询顺序与重试判断

- 先确定目标地域与 `FileSystemType`，再执行可用区查询；任务给定类型时显式传参，未给定时按官方默认值处理。
- 按用途选择输出：只需要可用区 ID 列表时取 `ZoneIds`；需要更完整的可用区信息时取 `Zones`，字段结构仍以官方 schema 为准。
- 查询结果为空或缺少目标可用区时，先核对 `FileSystemType`、目标地域与账号权限；确认输入仍不满足需求后，再评估是否更换目标地域或文件系统类型。修正输入或目标后再查询，才有新的判断意义。
- 相同输入的反复查询不能替代核对；也不要把某次查询结果固化为静态白名单。
- 静态校验报错时优先检查结构与引用：`Fn::GetAtt` 的资源名与属性名、`Condition` 指向、条件表达式和输出定义；修复后再复核整体模板，不要先假设云端结果异常。

## 输入条件与输出属性

以下属性均位于 `DATASOURCE::NAS::Zones` 资源的 `Properties` 下：

- `FileSystemType`：可选 String，查询输入条件；官方默认值为 `all`。常见示例包括 `standard`（通用型）与 `extreme`（极速型），完整枚举与部署模式以 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones) 为准，不要把常见示例当作校验白名单。
- `RefreshOptions`：可选 String，控制栈更新时数据源的刷新策略；官方允许值包括 `Always` 与 `Never`，其他取值与默认值以官方 schema 为准。
- 可用输出属性：`ZoneIds` 与 `Zones`。`ZoneIds` 返回可用区 ID 列表，适合直接展示或后续引用；`Zones` 返回更完整的可用区详情，字段结构以官方 schema 为准。

## 局部模板写法

三段片段分别对应参数、资源与输出；合并到同一 ROS 模板时保持同名引用。逻辑 ID、参数名与输出名以任务指定为准，不要照搬占位符。

```yaml
Parameters:
  <文件系统类型参数>:
    Type: String
```

```yaml
Resources:
  <可用区查询逻辑ID>:
    Type: DATASOURCE::NAS::Zones
    Properties:
      FileSystemType: {Ref: <文件系统类型参数>}
```

```yaml
Outputs:
  <可用区列表输出名>:
    Value:
      Fn::GetAtt: [<可用区查询逻辑ID>, ZoneIds]
```

若需要可用区详情而不是 ID 列表，把输出中的 `ZoneIds` 改为 `Zones`；两者都必须通过 `Fn::GetAtt` 引用已声明的数据源资源。

## 按环境条件启用查询

- 何时采用：需求明确要求用环境值选择是否执行可用区查询，例如只在主环境查询、其他环境不启用该数据源。普通查询不要自行加条件。
- 依赖：一个无默认值的 String 参数承载环境选择，`AllowedValues` 按需求给定顺序列出全部环境值；每个需求要求的环境值都应有对应条件，即使该条件没有被资源或输出引用。
- 条件命名与取值以任务为准。常见命名是 `Use` 加环境值首字母大写，例如环境值 `primary` 对应 `UsePrimary`；这类名称不是产品枚举。
- 条件表达式用 `Fn::Equals`，第一个操作数引用环境参数，第二个操作数为对应环境值；资源与输出在自身定义内写 `Condition`，并指向已声明的条件名。
- 环境开关不能替代查询过滤：`FileSystemType` 仍是 `DATASOURCE::NAS::Zones` 的查询输入，`Condition` 不是数据源的过滤属性。

```yaml
Parameters:
  <环境选择参数>:
    Type: String
    AllowedValues: [<环境值1>, <环境值2>]
```

```yaml
Conditions:
  <条件1>:
    Fn::Equals: [{Ref: <环境选择参数>}, <环境值1>]
  <条件2>:
    Fn::Equals: [{Ref: <环境选择参数>}, <环境值2>]
```

以一个环境条件示例说明名称对应关系：`Mode` 为环境选择参数，`AllowedValues` 依序为 `primary`、`preview`；`UsePrimary` 与 `UsePreview` 分别比较 `{Ref: Mode}` 与对应环境值；`Primary` 为可用区查询资源，`PrimaryFileSystemType` 提供其 `FileSystemType` 输入；`PrimaryResult` 输出引用 `Fn::GetAtt [Primary, ZoneIds]`。以下局部片段只展示条件资源与输出，不是完整模板；`primary`、`preview` 是环境取值示例，不是 NAS 产品枚举：

```json
{
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::NAS::Zones",
      "Condition": "UsePrimary",
      "Properties": {
        "FileSystemType": {
          "Ref": "PrimaryFileSystemType"
        }
      }
    }
  }
}
```

```json
{
  "Outputs": {
    "PrimaryResult": {
      "Condition": "UsePrimary",
      "Value": {
        "Fn::GetAtt": ["Primary", "ZoneIds"]
      }
    }
  }
}
```

## 静态校验与易错边界

- 合并后的模板可静态核对：`FileSystemType` 位于资源 `Properties` 下并引用已声明的 String 参数；`Fn::GetAtt` 的资源目标已声明，属性名只能是 `ZoneIds` 或 `Zones`；输出名与需求对应。
- 带环境条件时另核对：`Condition` 位于资源与输出定义内且指向已声明的条件名；每个 `Fn::Equals` 的第一个操作数引用环境参数、第二个操作数为对应环境值；需求要求的每个环境值都有条件；资源与输出共用同一条件时保持一致。
- `FileSystemType` 是查询输入条件，不是 ROS `Conditions` 段；需求要求环境条件时按任务指定的条件表达式另行声明，不要用属性替代。
- 不要在知识页或模板里固化某地域的可用区结果；云端支持范围、库存与配额只能在实际部署环境中确认。
- `RefreshOptions` 仅在需求要求时写入；默认行为与完整取值以官方 schema 为准。
- 数据源查询成功不代表后续 `FileSystem` 或 `MountTarget` 一定可创建；还需要结合账号权限、配额、网络与目标可用区实际状态确认。

## 官方来源

- `DATASOURCE::NAS::Zones`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones
- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
