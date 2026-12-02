# 容器镜像服务 ACR 企业版（CR）

本页是 ROS 模板生成与离线校验的产品参考，聚焦容器镜像服务 ACR（Container Registry）企业版：企业实例、命名空间、镜像仓库与 VPC 内网访问的资源关系、关键字段、可引用输出与条件约束。页面路径：`knowledge://clouds/aliyun/products/cr/cr.md`。适用于 `ROSTemplateFormatVersion` 为 `2015-09-01` 的 ROS 模板。本页仅支撑模板生成与离线结构校验；地域支持、付费与额度、账号权限、网络可达性与运行时健康须由部署方另行核验，不代表库存、权限、部署或运行时健康已验证。

## 导航

- 产品索引：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板最佳实践：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范与 AssociationProperty：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资源关系与生命周期

- 层级：企业实例（`InstanceId`）→ 命名空间（名称）→ 镜像仓库（`RepoNamespace` + `RepoName`）。同一实例下的命名空间、仓库与 VPC 绑定必须使用同一个企业实例 ID。
- VPC 内网绑定（`ALIYUN::CR::InstanceVpcEndpointLinkedVpc`）是实例级能力，把已有企业实例的指定模块挂到已有同地域 VPC 与该 VPC 内的交换机；独立于命名空间与仓库的创建，本身不创建实例、仓库或网络资源。
- 复用已有实例：实例 ID 由输入参数提供，参数的 `AssociationProperty` 用 `ALIYUN::CR::Instance::InstanceId`（前缀是 `ALIYUN::CR::Instance`，不是 `InstanceV2`）；栈内不创建实例，也不要误建 `ALIYUN::CR::InstanceV2`，命名空间、仓库与 VPC 绑定均引用该 ID。
- 复用已有命名空间：只引用其名称，不重复创建。
- 随栈新建实例：用 `ALIYUN::CR::InstanceV2`（付费资源），创建后通过 `Fn::GetAtt` 取 `InstanceId` 供同栈下游资源引用。
- 随栈新建命名空间与仓库：用 `ALIYUN::CR::Namespace` / `ALIYUN::CR::Repository`，属于栈生命周期。适合供下游使用的输出值：命名空间名称（返回值 `Namespace`）、命名空间身份值（`NamespaceId`）、仓库身份值（`RepoId`）、已绑定的 VPC 与交换机（`VpcId`、`VswitchId`）。
- 仓库读写权限、镜像可见性（`PRIVATE`/`PUBLIC`）与网络可达性是三个独立条件：创建私有仓库不会自动绑定 VPC；绑定 VPC 不会发布镜像或授予拉取权限。

## 标识符区分

| 概念 | 字段 / 属性 | 说明 |
| --- | --- | --- |
| 企业实例 ID | `InstanceId` | 同实例的命名空间、仓库、VPC 绑定共用 |
| 命名空间名称 | `ALIYUN::CR::Namespace` 的输入属性 `Namespace`；`Fn::GetAtt` 返回值 `Namespace` | 输入与返回同名，都是名称字符串，供 `RepoNamespace` 引用 |
| 命名空间身份值 | `Fn::GetAtt` 的 `NamespaceId` | 与名称不同的身份值，适合作 ID 类输出 |
| 仓库名称 | 输入属性 `RepoName`；返回值 `RepoName` | 仓库在命名空间内的名称 |
| 仓库身份值 | `Fn::GetAtt` 的 `RepoId` | 适合作为输出供下游引用 |

`ALIYUN::CR::Repository` 的 `RepoNamespace` 接收命名空间名称，不是 `NamespaceId`。

## 常用资源与关键属性

以下字段均为所属资源 `Properties` 下的顶层平铺属性，完整路径写作 `Properties.<属性名>`；不得凭字段名或 API/SDK 参数推断 ROS 层级。各资源的完整必填/条件必填清单以目标官方 schema 为准。

### ALIYUN::CR::InstanceV2（新建付费企业实例）

- 按费用与版本要求选择 `Properties.PaymentType`、`Properties.InstanceType`、`Properties.Period`；存储可用默认或自定义 OSS。
- 这些字段的具体枚举、取值范围与存储配置的嵌套键名本页未确认；使用前逐项核对目标官方 schema（见来源），无法确认则明确说明，不得臆造。
- 可引用输出：`InstanceId`（`Fn::GetAtt`）。

### ALIYUN::CR::Namespace（命名空间）

- `Properties.InstanceId`：String，必填，所属企业实例 ID。
- `Properties.Namespace`：String，必填，命名空间名称；输入属性与 `Fn::GetAtt` 返回值 `Namespace` 同名。`NamespaceName` 是 OpenAPI/SDK 参数名，不是 ROS 属性键，不得写入 `Properties`，也不能用作 `Fn::GetAtt` 属性名。
- `Properties.AutoCreateRepo`：Boolean，可选，推送镜像时是否自动创建仓库；要求禁止自动建仓时显式置 `false`，需要仓库时必须显式声明 `ALIYUN::CR::Repository`。
- `Properties.DefaultRepoType`：String，可选，枚举 `PRIVATE`/`PUBLIC`，自动创建仓库时的默认可见性。
- `Fn::GetAtt` 可引用返回（本地官方快照标记 `attributes_complete=true`）：`Namespace`（名称）、`NamespaceId`（身份值）、`InstanceId`。`Ref` 返回 String。

最短局部示例（占位符；逻辑 ID 与参数名以用户指定为准）：

```json
"Namespace": { "Ref": "<命名空间名称参数>" }
```

### ALIYUN::CR::Repository（镜像仓库）

- `Properties.InstanceId`：String，必填，须与命名空间所属企业实例一致。
- `Properties.RepoNamespace`：String，必填，命名空间名称（不是 `NamespaceId`）；引用同栈新建的命名空间时用 `Fn::GetAtt` 取其 `Namespace` 返回值。
- `Properties.RepoName`：String，必填，仓库名称。
- `Properties.RepoType`：String，必填，枚举 `PRIVATE`/`PUBLIC`。
- `Properties.Summary`：String，必填，仓库摘要，不可省略。
- `Properties.TagImmutability`：Boolean，可选，标签不可变；仅在用户要求时显式置 `true`。
- `Fn::GetAtt` 可引用返回：`RepoId`、`RepoName`、`RepoNamespace`、`RepoType`、`InstanceId`。`Ref` 返回 String。

最短局部示例（占位符；逻辑 ID 以用户指定为准）：

```json
"RepoNamespace": { "Fn::GetAtt": ["<命名空间资源逻辑ID>", "Namespace"] }
```

### ALIYUN::CR::InstanceVpcEndpointLinkedVpc（VPC 内网绑定）

将已有企业实例的指定模块挂到已有同地域 VPC 及该 VPC 中的交换机；仅当需要 VPC 内网访问且已有同地域 VPC/交换机时使用。

| 属性路径 | 类型 / 取值 | 说明 |
| --- | --- | --- |
| `Properties.InstanceId` | String | 已有企业实例 ID，与同实例的命名空间、仓库共用 |
| `Properties.VpcId` | String | 已有 VPC ID，须与实例同地域 |
| `Properties.VswitchId` | String | 该 VPC 内的交换机 ID；键拼写为 `VswitchId`（小写 s），不是 `VSwitchId` |
| `Properties.ModuleName` | 枚举 `Registry`/`Chart` | 接入的模块；镜像仓库接入用 `Registry` |
| `Properties.EnableCreateDNSRecordInPvzt` | Boolean | 是否为该 VPC 自动写入 PrivateZone 解析记录；用户自管解析、不需要自动创建时显式设为 `false` |

- 可引用输出（`Fn::GetAtt`，本地官方快照完整清单）：`InstanceId`、`VpcId`、`VswitchId`（与属性同名同拼写）。`Ref` 返回 String。
- 完整必填键清单以官方 schema 为准，不得凭字段名推断。

最短局部示例（占位符，仅示意属性路径与拼写；逻辑 ID 与参数名以用户指定为准）：

```json
"Properties": {
  "InstanceId": { "Ref": "<实例ID参数>" },
  "VpcId": { "Ref": "<VPC参数>" },
  "VswitchId": { "Ref": "<交换机参数>" }
}
```

## 参数选择器与联动

- 常用输入 `AssociationProperty`：已有企业实例用 `ALIYUN::CR::Instance::InstanceId`；已有 VPC 用 `ALIYUN::ECS::VPC::VPCId`；已有交换机用 `ALIYUN::ECS::VSwitch::VSwitchId`。用户指定其他合法值时从其指定；完整选择器表见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 交换机选择器新旧标识：本地选择器规范中同时存在 `ALIYUN::VPC::VSwitch::VSwitchId`（新标识）与 `ALIYUN::ECS::VSwitch::VSwitchId`（旧标识）。旧标识被标记弃用（deprecated）但仍被 ROS 识别，离线校验仅产生 `ROS5301` 警告，不阻断模板。用户明确指定选择器取值时逐字保留，不得因弃用警告擅自替换。
- 参数级配置对象 `Parameters.<ParamName>.AssociationPropertyMetadata`（属于参数，不属于资源 `Properties`）可用 `RegionId`（如 `"${ALIYUN::Region}"`）与 `VpcId`（如 `"${<VpcIdParam>}"`）把交换机选择级联限定到所选 VPC。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分一律保留。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::Region`）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- 属性值来自用户输入时用 `Ref` 引用对应参数；输出来自资源属性时用 `Fn::GetAtt`。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的可选能力（自动建仓、标签不可变性、PrivateZone 自动解析、VPC 绑定等）仅在用户要求或适用条件满足时启用。
- 本页的资源类型约束只适用于模板中本次涉及的 CR 资源，不据此删除既有非目标资源。
- 任务必需但未确认的字段应查询目标官方 ROS schema；无法确认时在交付说明中写明缺口，不得臆造。

## 易错差异

- 名称与 ID 混用：`RepoNamespace` 要名称；命名空间输入属性与返回值都叫 `Namespace`；`NamespaceId` 是身份值，不能填进 `RepoNamespace`。把 OpenAPI 参数 `NamespaceName` 写进 `Properties` 会导致属性不识别，且缺失必填的 `Namespace`。
- 实例 ID 一致：命名空间与仓库的 `InstanceId` 必须一致，且与输入参数或新建实例提供的 ID 一致。
- `AutoCreateRepo=false` 时推送镜像不会自动建仓；需要仓库时必须显式声明 `ALIYUN::CR::Repository`。
- `Summary` 为必填属性，遗漏会导致校验失败。
- 私有仓库不等于内网可达：`PRIVATE` 只控制可见性，内网拉取还需 VPC 绑定与相应权限。
- `VswitchId` 拼写：写成 `VSwitchId` 会导致属性不识别；参数选择器标识中的 `VSwitchId`（如 `ALIYUN::ECS::VSwitch::VSwitchId`）与资源属性键 `VswitchId` 是两回事，不得互相改写。
- ROS 属性拼写不等于 OpenAPI/SDK 参数拼写：不要凭 `CreateInstanceVpcEndpointLinkedVpc` 等 API 的入参名推断 ROS 属性键与层级；PrivateZone 开关键固定为 `EnableCreateDNSRecordInPvzt`，不要写成 `EnableCreateDNS`、`IsDefaultCreateDns` 等变体。
- `EnableCreateDNSRecordInPvzt` 只控制 PrivateZone 自动解析，不决定网络连通本身。
- VPC 绑定的资源类型固定为 `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`；不要根据用户给的逻辑 ID 或 API 动作名拼造资源类型。
- 实例参数选择器：`AssociationProperty` 用 `ALIYUN::CR::Instance::InstanceId`，不要写成 `InstanceV2` 前缀。
- `ros_official_resource_index.json` 的 `attributeFields`（如 `NamespaceName`、`RepoNamespaceName`）是 OpenAPI 风格的标识元数据：既不能作为 `Fn::GetAtt` 属性名依据，也不是 ROS 输入属性键（命名空间输入属性是 `Namespace`，仓库的命名空间输入属性是 `RepoNamespace`）；返回值以 `ros_resource_value_specs.json` 的 `attributes` 为准。

## 查询顺序与离线校验

1. 先读本页；通用 ROS 规则查导航中的 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
2. 返回值与参数选择器可用本地离线数据核对（下列路径相对 iac-code 源码根）。定位源码根：优先通过可导入的 `iac_code` 包解析，数据目录即 `pathlib.Path(iac_code.__file__).resolve().parent / "tools/cloud/aliyun/ros_validation/data"`；也可从 bundled iac-aliyun 技能所在源码树定位。不要按工作区或执行目录布局猜测绝对路径，也不要用 `glob.glob('/**/<文件名>', recursive=True)` 之类的全盘递归搜索（会长时间超时）：
   - `src/iac_code/tools/cloud/aliyun/ros_validation/data/ros_resource_value_specs.json`：`resources[]` 按 `resource_type` 过滤，`attributes`/`attribute_types` 给出完整 `Fn::GetAtt` 返回清单，`ref_type` 给出 `Ref` 返回类型，`official_evidence` 附官方页面快照来源；CR 返回值以此文件为准。
   - `src/iac_code/tools/cloud/aliyun/ros_validation/data/ros_association_property_specs.json`：`AssociationProperty` 取值（含 `ALIYUN::CR::Instance::InstanceId`）。
   - `src/iac_code/tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json`：标识与父级元数据（如 `ALIYUN::CR::Namespace` 的 `identifierField=NamespaceId`、`parentFields=["InstanceId"]`）。
   - 本地数据不含 CR 资源的完整属性 schema；不要为寻找属性清单做全盘文件搜索，属性细节以本页与官方 schema 为准。
3. 本页未覆盖或存疑的字段：在允许调用元数据接口时，通过 ROS 元数据接口 `GetResourceType`（aliyun_api，product=ros）或官方文档查询目标资源 schema。元数据接口临时不可用时：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，回退到本页与已确认知识，不得把临时故障当作 API 不受支持，也不得凭记忆猜测字段拼写。文档搜索因网络原因失败时同理：重试一次后报告，不重复无效请求。任务禁止网络或云账号访问时，未确认字段直接说明缺口，不调用云 API。
4. 模板写完后用本地校验器做离线结构校验。`validate_ros_template`、`MaterializedTemplateSource`、`RequestValidationContext` 均从 `iac_code.tools.cloud.aliyun.ros_validation.validator` 导入（不存在 `ros_validation.source` 子模块）。若 `iac_code` 不在导入路径上，从源码根（含 `iac_code` 包的那层目录，即 `src`）运行，或把该目录加入 `sys.path`，不要为此全盘搜索。最短示例（`text` 为模板字符串）：

```python
from iac_code.tools.cloud.aliyun.ros_validation.validator import (
    validate_ros_template, RequestValidationContext, MaterializedTemplateSource)
report = validate_ros_template(MaterializedTemplateSource(text),
                               RequestValidationContext(action="ValidateTemplate"))
diags = getattr(report, "diagnostics", [])
```

   按诊断的 `severity` 分级处理，而非只看数量：`ERROR` 才阻断、必须修复；`WARNING`/`LIMITATION` 不阻断，如实报告即可，不要仅凭它们改动模板或用户指定的内容。0 个 `ERROR` 仅代表离线结构通过，不代表云端可部署。常见非阻断诊断：
   - `ROS5305`（`LIMITATION`）：`AssociationPropertyMetadata` 里的 `${ALIYUN::Region}`、`${<参数名>}` 等引用在运行时才解析，离线校验不检查其指向；不要仅凭此限制改动模板。
   - `ROS5301`（`WARNING`）：`AssociationProperty` 取值被标记弃用但仍被 ROS 识别（如 `ALIYUN::ECS::VSwitch::VSwitchId`）；用户明确指定时逐字保留，见「参数选择器与联动」。
5. 校验要点：模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；必填属性齐全（如 `Repository.Summary`）；枚举取值合法（`PRIVATE`/`PUBLIC`、`Registry`/`Chart`）；`Fn::GetAtt` 属性名合法且目标为已声明资源；`Ref` 目标合法；同栈 CR 资源实例 ID 一致；用户指定逻辑 ID 逐字保留。

## 官方来源

- `ALIYUN::CR::InstanceV2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2
- `ALIYUN::CR::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace
- `ALIYUN::CR::Repository`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository
- `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc

本地 `ros_resource_value_specs.json` 的 `official_evidence` 即上述官方页面的离线快照，可作返回值与 `Ref` 类型的核对依据；本页字段与规则以上述官方 ROS schema 为最终依据，未覆盖字段与版本差异的查询时机见「查询顺序与离线校验」。