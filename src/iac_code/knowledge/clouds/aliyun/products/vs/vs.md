# 视频监控（VS）ROS 资源参考

本页覆盖阿里云视频监控（Video Surveillance，VS）在原生 ROS 模板中的核心资源 `ALIYUN::VS::Group`（视频监控空间/分组），依据官方属性摘要整理资源关系、必填与可选属性、条件约束、引用规则与离线校验。页面地址：`knowledge://clouds/aliyun/products/vs/vs.md`。本页知识仅支撑模板生成与离线校验层面的结论，不宣称库存、权限、部署或运行时健康已验证。其他 VS 资源类型未在本页覆盖，使用前应查询 ROS 官方资源目录或 `GetResourceType`，不得凭本页推断。

## 导航

- [资源关系与创建依赖](#资源关系与创建依赖)
- [属性约束](#属性约束)
- [条件约束与易错点](#条件约束与易错点)
- [输出属性](#输出属性)
- [引用与编写规则](#引用与编写规则)
- [典型场景示例](#典型场景示例)
- [离线校验清单](#离线校验清单)
- [查询顺序与重试](#查询顺序与重试)
- [官方来源](#官方来源)

## 资源关系与创建依赖

- `ALIYUN::VS::Group` 用于创建视频监控空间（分组）；模板中每个资源必须显式声明 `Properties`，全部业务属性位于该资源的 `Properties` 下。
- 官方摘要中的属性均为标量（string/boolean），无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。同一模板可声明多个该类型资源，各自独立满足必填约束。
- 官方属性摘要未声明对其他 ROS 资源的强制创建依赖。`PlayDomain`（播流域名）、`PushDomain`（推流域名，官方注明仅适用于 rtmp 接入的空间）、`Region`（空间所属地域，作为服务中心）等取值由调用方提供（例如通过 String 参数传入）。
- 域名本身的申请与配置不属于该资源的属性；涉及的前置资源与流程以官方文档为准，本页不推断具体域名资源类型。

## 属性约束

以下字段均位于 `ALIYUN::VS::Group` 的 `Properties` 下，依据官方属性摘要核对。

必填属性（均为 string）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `InProtocol` | string | 空间接入协议，官方文档支持 `gb28181`、`rtmp` |
| `Name` | string | 空间名称 |
| `OutProtocol` | string | 空间播放协议，支持多值，用英文逗号分隔的字符串（不是 JSON 列表）；每个取值限于 `flv`、`hls`、`rtmp` |
| `PlayDomain` | string | 空间播流使用的域名 |
| `PushDomain` | string | 空间推流使用的域名；官方摘要列为必填，同时注明仅适用于 `rtmp` 接入的空间 |
| `Region` | string | 空间所属地域（服务中心）；摘要未给出取值枚举，取值以官方文档 / schema 为准 |

可选属性（能力介绍，非默认写入）：

| 属性 | 类型 | 说明 |
| --- | --- | --- |
| `App` | string | 空间使用的应用名，默认 `live` |
| `Callback` | string | 空间回调，用于更新设备 / 流状态 |
| `Description` | string | 空间描述 |
| `Enabled` | boolean | 空间是否启用 |
| `LazyPull` | boolean | 是否启用按需拉流，默认 `false` |

## 条件约束与易错点

- 公开 ROS 文档和冻结 schema 均将 `PushDomain` 标为必填。该字段仅在 `InProtocol=rtmp` 时生效。GB/T 28181 场景仍需满足 schema 的字段要求，具体提交值由调用方按目标环境确认。
- `OutProtocol` 多值必须写成英文逗号分隔的字符串（如 `flv,hls`），每个值必须在枚举内；`InProtocol` 只能取 `gb28181` 或 `rtmp`。不得写入枚举之外的协议值。
- 不固化未核实的域名、地域、协议等取值；用户明确指定的取值与命名必须逐字落实到对应属性或参数。

## 输出属性

- `ALIYUN::VS::Group` 的 `Fn::GetAtt` 可用输出属性：`GbId`、`GbIp`、`GbPort`、`Id`。
- 输出分组标识可使用 `Id`，例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "Id"]}`。
- 官方摘要未说明 `GbId`、`GbIp`、`GbPort` 的精确含义、返回格式与适用接入协议；如需依赖其具体语义，使用前应查询官方资源文档或 `ROS/GetResourceType` 确认，不得凭属性名推断。

## 引用与编写规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数（以官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形式为 `["<资源逻辑ID>", "<属性名>"]`；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标不同，必须分别区分，不得合并为同一组规则或混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或其默认值；可选能力（如 `App`、`Callback`、`Enabled`、`LazyPull`）仅介绍启用条件，在用户明确要求或场景条件需要时写入。用户显式指定的取值必须写入对应 ROS 属性，即使与服务默认值相同。
- 用户指定的命名及未授权改动的部分必须保留；产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 需要按参数选择创建/跳过资源时，可用 `Conditions` 中的 `Fn::Equals`（第一个操作数 `Ref` 已声明参数，第二个为指定值），并让资源与对应输出使用同一条件；这是通用 ROS 模式，不是 VS 的产品限制。
- `AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 任务必需但本页未确认的字段，查询目标官方 schema（`ROS/GetResourceType`）；无法确认时在交付说明中如实写明，不引入未核实的参数取值、产品范围或部署能力。

## 典型场景示例

典型场景：用 ROS 模板创建一个 rtmp 接入的视频监控空间并输出分组 `Id`。`Name`、`PlayDomain`、`PushDomain`、`Region` 由调用方通过 String 参数提供取值；`InProtocol`、`OutProtocol` 按场景直接写入官方枚举内的固定值（`flv,rtmp` 演示 `OutProtocol` 逗号分隔多值写法），用户要求参数化协议取值时同样以 `Ref` 引用对应 String 参数并核对枚举。以下逻辑 ID 与参数名仅为通用占位符，实际生成时以用户指定为准逐字替换；示例中的枚举取值来自官方约束：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "GroupName": { "Type": "String" },
    "PlayDomain": { "Type": "String" },
    "PushDomain": { "Type": "String" },
    "RegionId": { "Type": "String" }
  },
  "Resources": {
    "VsGroup": {
      "Type": "ALIYUN::VS::Group",
      "Properties": {
        "InProtocol": "rtmp",
        "Name": { "Ref": "GroupName" },
        "OutProtocol": "flv,rtmp",
        "PlayDomain": { "Ref": "PlayDomain" },
        "PushDomain": { "Ref": "PushDomain" },
        "Region": { "Ref": "RegionId" }
      }
    }
  },
  "Outputs": {
    "GroupId": { "Label": "业务空间 ID", "Value": { "Fn::GetAtt": ["VsGroup", "Id"] } }
  }
}
```

## 离线校验清单

交付前逐项核对：

- 模板可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；每个资源显式声明 `Properties`。
- 资源 `Type` 为 `ALIYUN::VS::Group`，六个必填属性齐全、类型正确；`InProtocol` 取值在 `gb28181`/`rtmp` 内；`OutProtocol` 为逗号分隔字符串且每个值在 `flv`/`hls`/`rtmp` 内。
- 每个 `Ref` 目标为已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 目标为已声明资源，且属性在 `GbId`/`GbIp`/`GbPort`/`Id` 内。
- 资源逻辑 ID、参数名与用户指定逐字一致；用户指定的 `Ref`、`Fn::GetAtt` 表达式与参数元数据逐项核对；使用 `Conditions` 时核对 `Fn::Equals` 表达式及资源与输出的条件。
- 验证边界：模板校验通过不等于云端库存、权限、可部署性或运行时健康已验证，不得宣称未执行的云端结果。

## 查询顺序与重试

1. 先使用本页与随任务提供的离线官方知识确认字段约束。
2. 未覆盖字段、取值含义或版本差异：调用 `ROS/GetResourceType` 查询目标资源官方 schema，或检索官方文档。
3. `GetResourceType` 元数据暂时不可用时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，回退离线官方知识做结构校验，并在交付说明中注明 schema 未经 API 核实，不得据此认定该 API 不受支持。
4. 文档搜索遇到临时网络或名称解析失败时同样重试一次，再回退离线知识；仍无法确认的字段在交付说明中注明。

## 官方来源

- `ALIYUN::VS::Group` 资源文档（必填/可选属性、枚举与输出属性）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472
- 本页字段依据随任务提供的官方资源目录与 `GetResourceType` 属性摘要（离线来源，URL 仅记录出处）；版本差异或未覆盖字段以目标官方 schema 实时查询结果为准。
