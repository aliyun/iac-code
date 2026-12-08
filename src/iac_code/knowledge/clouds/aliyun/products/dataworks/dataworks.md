# 大数据开发治理平台 DataWorks ROS 参考

本页地址：`knowledge://clouds/aliyun/products/dataworks/dataworks.md`。适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`，JSON/YAML）中生成或修改 `ALIYUN::DataWorks::Project`（工作空间）与 `ALIYUN::DataWorks::Route`（路由）资源，并做离线结构校验；典型场景为同一模板中声明工作空间与路由。字段约束依据官方资源定义与 ROS `GetResourceType` 属性摘要核对（来源见文末）。其他 DataWorks 资源类型本页未覆盖，涉及时应查询目标官方 schema 确认，不得凭字段名或 API/SDK 参数推断 ROS 层级。本页仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

共享 Wiki：

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 原生模板最佳实践（条件部署、常用函数、输出规范）
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：模板参数规范（AssociationProperty、Label、分组）
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识与专题导航

本页章节：

- [资源关系与依赖](#资源关系与依赖)
- [查询顺序与临时失败重试](#查询顺序与临时失败重试)
- [通用模板规则](#通用模板规则)
- [ALIYUN::DataWorks::Project](#aliyundataworksproject)
- [ALIYUN::DataWorks::Route](#aliyundataworksroute)
- [易错差异](#易错差异)
- [最短局部示例](#最短局部示例)
- [必要校验](#必要校验)
- [官方来源](#官方来源)

资源速查：`ALIYUN::DataWorks::Project` 为工作空间，必填 `ProjectIdentifier`；`ALIYUN::DataWorks::Route` 为路由，必填 `DestinationCidr`、`NetworkId`，归属于网络资源。

## 资源关系与依赖

- `ALIYUN::DataWorks::Project` 可独立声明；唯一必填属性为 `ProjectIdentifier`，可选通过 `ResourceGroupId` 关联资源组。
- `ALIYUN::DataWorks::Route` 归属于网络资源：`NetworkId`（integer，必填）必须指向已存在的网络资源 ID；可选通过 `DwResourceGroupId` 指定所属资源组。
- 官方摘要未给出 Project 与 Route 之间的直接属性依赖，Route 也没有指向 Project 的字段：同一模板声明两者时，各自满足必填约束并显式写出 `Properties`；不要虚构 `ProjectId` 之类未核实的属性，也不要假定 Project 的输出可充当 `Route.NetworkId`。仅在存在真实顺序要求且隐式引用不足时用 `DependsOn` 显式声明创建顺序。
- `NetworkId` 所指网络资源的类型名与可用输出未被本页覆盖：若该网络资源在同一模板声明，先查询其官方 schema，确认可用输出与引用方式后再写 `Ref`/`Fn::GetAtt` 建立隐式依赖，确保网络资源先于路由创建；若由调用方提供，则用 Number 参数传入整数 ID。

## 查询顺序与临时失败重试

1. 先读本页与随附离线官方知识，确定资源类型、必填属性、约束与可用输出。
2. 需要精确 schema、未覆盖字段或版本差异时，查询目标资源类型的官方 schema：环境提供 `aliyun_api` 时按共享最佳实践调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；模板生成环境仅提供 `aliyun_api_doc` 时，调用 `aliyun_api_doc(product="ROS", action="GetResourceType", detail="full")`。
3. 仍不足时用 `aliyun_doc_search`（ROS 传 category_id=28850）查官方文档，或查阅文末官方 URL。
4. `GetResourceType` 元数据临时不可用属瞬时故障：短等待后对同一调用重试一次；仍失败则如实报告临时故障并改用官方文档核对，不得据此认定该 API 或资源类型不受支持，也不得臆造字段。
5. 文档搜索出现域名解析类失败（如 `Temporary failure in name resolution`）同为瞬时故障：改用离线供给知识与已有资源定义完成核对，并标注未能在线确认的项。
6. 任务必需但无法确认的字段：查询目标官方 schema；仍无法确认时在交付说明中写明，不假定参数值或云端结果。

## 通用模板规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例一律使用占位符，不构成命名建议。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性（见各资源「可用输出属性」列表）；不能把参数或伪参数作为被取属性的资源。两条规则的目标集合不同，各自独立，不得合并混用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不主动添加未被要求的可选元数据（如参数级 `Description`、`AllowedPattern`）；常用可选能力见各资源属性表并说明启用条件，是否写入以用户要求为准。
- 用户明确指定的取值（如模式、版本、规格或配套云服务选择）必须显式写入对应 ROS 属性，即使等于服务默认值；回读时确认没有遗漏。
- 参数由调用方提供时，参数定义不写 `Default`；`AllowedValues` 的取值与顺序按用户要求原样保留。
- 条件部署：用参数加 `Fn::Equals` 定义条件时，条件名、参数名、`AllowedValues` 取值及顺序、`Fn::Equals` 操作数顺序均以用户指定为准；资源与引用其属性的输出使用同一 `Condition`。通用写法另见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 输出与参数元数据：共享最佳实践要求输出定义 `Label`（见 ros-template.md），用户明确限定输出结构或字段时以用户要求为准，不添加未被要求的字段；`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写（见 template-parameters.md）。
- 修改既有模板时，资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动的部分必须保留。

## ALIYUN::DataWorks::Project

声明 DataWorks 工作空间。下列属性均位于 `Resources.<逻辑ID>.Properties` 下：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `ProjectIdentifier` | string | 是 | 工作空间名称；`AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{2,27}$`，即字母开头、可含字母/数字/下划线、总长 3–28（与文字描述的冲突见「易错差异」） |
| `ProjectName` | string | 否 | 显示名；`Length` Min 3、Max 28；未提供时与 `ProjectIdentifier` 相同 |
| `ProjectDescription` | string | 否 | 工作空间描述；`Length` Max 80；未提供时与 `ProjectIdentifier` 相同 |
| `ProjectMode` | integer | 否 | 工作空间模式；`AllowedValues` 为 `[2, 3]`；各取值的语义差异供给摘要未展开，需要时查询官方 schema 与文档，不要猜测枚举含义 |
| `DisableDevelopment` | boolean | 否 | `true` 禁用 Development 角色，`false` 启用；默认值未在供给摘要中完整给出，依赖默认行为前查询官方 schema |
| `IsAllowDownload` | boolean | 否 | 是否允许 DataStudio 查询结果下载；`true` 允许、`false` 不允许；默认 `true` |
| `ResourceGroupId` | string | 否 | 资源组 ID |
| `Tags` | list | 否 | 创建工作空间时最多 20 个标签（`Length` Max 20）；列表项含 `Key`（必填）、`Value`，完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`，不是资源顶层属性 |

可用输出属性（`Fn::GetAtt`）：`EnvTypes`、`Id`、`IsDefault`、`ProjectIdentifier`、`ProtectedMode`、`ResidentArea`、`SchedulerMaxRetryTimes`、`SchedulerRetryInterval`、`TablePrivacyMode`。

- 需要工作空间 ID 时使用 `Id`，常用于模板 `Outputs`。`Ref` 对该资源的返回值未在供给摘要中给出，使用前查询官方 schema 确认。
- 用户要求在参数层面校验工作空间名称时，可在 `Parameters.<参数名>` 内写 `AllowedPattern`，取值与上表一致；未被要求时不主动添加。

## ALIYUN::DataWorks::Route

声明 DataWorks 路由。下列属性均位于 `Resources.<逻辑ID>.Properties` 下：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DestinationCidr` | string | 是 | 目的路由的网段（CIDR） |
| `NetworkId` | integer | 是 | 路由所属网络资源的 ID；ROS 类型为 integer，JSON 中不要写成字符串；引用参数时参数 `Type` 应为 `Number` 或传整数值，不要接 String 参数 |
| `DwResourceGroupId` | string | 否 | 路由所属资源组的 ID |

可用输出属性（`Fn::GetAtt`）：`CreateTime`、`DestinationCidr`、`DwResourceGroupId`、`NetworkId`、`ResourceId`、`RouteId`。`RouteId` 与 `ResourceId` 是两个不同的输出属性，按用户指定选用，不得互换或混用。

依赖与网络资源确认见「资源关系与依赖」：`NetworkId` 必须指向已存在的网络资源，不能用 Project 的 `Id` 输出充当。

## 易错差异

- `ProjectIdentifier` 的官方文字描述称可以字母或数字开头，但 `AllowedPattern` 硬性要求以字母开头；校验以 `AllowedPattern` 为准。
- `ProjectName`（3–28 字符）与 `ProjectDescription`（最长 80 字符）长度约束不同，二者缺省时都回落到 `ProjectIdentifier`，不要混淆。
- 资源组字段名不同：Project 用 `Properties.ResourceGroupId`，Route 用 `Properties.DwResourceGroupId`，不可互换。
- `Route.NetworkId` 是网络资源 ID（integer），不是工作空间 ID；勿与 Project 的 `Id` 输出混用，勿写成字符串。
- `Tags` 的 `Key`/`Value` 是列表项字段，不要写成资源顶层属性；`Key` 必填。

## 最短局部示例

仅示意同一模板声明工作空间与路由的结构；占位符须替换为用户实际指定的逻辑 ID 与参数名，不是固定答案；只写用户要求与必填属性。`<IdentifierParameter>`、`<CidrParameter>` 为 String 参数，`<NetworkIdParameter>` 为 Number 参数；是否添加条件、`Label` 等按用户要求与「通用模板规则」决定：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Resources": {
    "<ProjectLogicalId>": {
      "Type": "ALIYUN::DataWorks::Project",
      "Properties": {
        "ProjectIdentifier": {"Ref": "<IdentifierParameter>"}
      }
    },
    "<RouteLogicalId>": {
      "Type": "ALIYUN::DataWorks::Route",
      "Properties": {
        "DestinationCidr": {"Ref": "<CidrParameter>"},
        "NetworkId": {"Ref": "<NetworkIdParameter>"}
      }
    }
  },
  "Outputs": {
    "<ProjectOutputName>": {
      "Value": {"Fn::GetAtt": ["<ProjectLogicalId>", "Id"]}
    },
    "<RouteOutputName>": {
      "Value": {"Fn::GetAtt": ["<RouteLogicalId>", "RouteId"]}
    }
  }
}
```

## 必要校验

- 模板 JSON 可解析；`Type` 拼写与官方资源类型完全一致；必填属性齐全：Project 的 `ProjectIdentifier`，Route 的 `DestinationCidr`、`NetworkId`。
- 逐项核对枚举、范围、长度与 `AllowedPattern`：`ProjectMode` 仅取 2 或 3，`NetworkId` 为 integer（Number 参数或整数值）；嵌套字段路径正确，区分 `Properties`、配置对象与列表项。
- `Ref` 目标均为已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 目标均为已声明资源，且所取属性在其可用输出列表内。
- 用户指定的逻辑 ID、参数名、输出名与引用表达式逐项回读核对，确认未被改名、加后缀或替换；使用条件时资源与输出的 `Condition` 一致；未添加用户未要求的资源、输出或可选属性；未授权改动的部分保持原样。
- 写入后回读文件复核；在线可用时调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 做云端模板校验。该工具不可用或网络故障导致无法在线校验时，完成本地结构核对并如实说明仅做了离线校验。
- 本页仅证明模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::DataWorks::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project
- `ALIYUN::DataWorks::Route`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route

字段约束以上述官方资源定义与 ROS `GetResourceType` 属性摘要为准；未覆盖字段或版本差异应在生成时查询目标官方 schema 确认。
