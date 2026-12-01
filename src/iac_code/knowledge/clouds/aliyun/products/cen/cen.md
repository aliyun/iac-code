# 云企业网 CEN 与企业版转发路由器

企业版转发路由器（Transit Router）场景的可复用产品知识：对象关系、接入关系与路由关系、常用字段与条件约束、易错差异、必要校验与官方来源。适用于 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中的 `ALIYUN::CEN::*` 资源。已核验知识限定同账号、单地域的企业版拓扑；跨账号、跨地域与 VBR、VPN 等其他网络实例接入见「适用范围与边界」。

## 适用范围与边界

- 本页限定同账号、单地域的企业版 CEN 拓扑：CEN 实例、转发路由器、VPC 连接（attachment）、转发路由器路由表、关联转发、路由传播与静态路由条目。
- 跨账号、跨地域（含带宽包）、VBR 专线、VPN 连接、基础版 CEN 各有独立资源与前置条件，必须查阅对应官方文档与资源 schema，不能由单地域 VPC 连接场景类推。
- 本页不核验真实库存、地域与可用区支持能力、网段冲突、权限、配额、费用、回程路由与流量可达性；这些由可信部署环境另行核验。模板离线语法校验通过不等于部署成功。
- `ALIYUN::CEN::CenInstanceAttachment` 与企业版 VPC 连接的 ROS 属性和适用场景不同，接入企业版转发路由器时不要混用或互相替换。

## 导航

| 页面 | 内容 |
|------|------|
| [knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md) | 产品知识与专题导航（共享 Wiki） |
| [knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) | ROS 原生模板结构与通用规范（引用、条件、Outputs 等） |
| [knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) | 参数规范：AssociationProperty、AssociationPropertyMetadata、Label、分组 |
| [knowledge://clouds/aliyun/products/vpc/vpc.md](knowledge://clouds/aliyun/products/vpc/vpc.md) | VPC、交换机、VPC 路由表与路由条目 |

## 对象关系

CEN 实例承载网络，地域内由企业版转发路由器连接网络实例并进行转发查表。层级链：CEN 实例 → 转发路由器 → 网络实例连接（attachment）→ 转发路由器路由表（系统或自定义）→ 关联转发 / 路由传播 / 静态路由条目。下列对象 ID 互不相同、互不等价，属性连线时任何场景都不能互相替代：

| 对象 | ROS 资源类型 | 主要返回属性 |
| --- | --- | --- |
| CEN 实例 | `ALIYUN::CEN::CenInstance` | `CenId` |
| 转发路由器 | `ALIYUN::CEN::TransitRouter` | `TransitRouterId`、`SystemTransitRouterRouteTableId` |
| VPC 连接 | `ALIYUN::CEN::TransitRouterVpcAttachment` | `TransitRouterAttachmentId` |
| 自定义转发路由器路由表 | `ALIYUN::CEN::TransitRouterRouteTable` | `TransitRouterRouteTableId` |
| 静态路由条目 | `ALIYUN::CEN::TransitRouterRouteEntry` | `TransitRouterRouteEntryId` |

- 接入关系：VPC ←(`VpcId` + `ZoneMappings`)→ VPC 连接 ←(`TransitRouterId`)→ 转发路由器 ←(`CenId`)→ CEN 实例。
- 路由关系：关联（Association）决定从该连接进入的流量在哪张转发路由器路由表查找下一跳；传播（Propagation）决定哪张转发路由器路由表学习该连接的路由。两者语义不同、相互独立，可分别配置到不同路由表。必要时在转发路由器路由表内写静态条目指定下一跳连接。
- 关联转发与路由传播都基于「连接 ID + 路由表 ID」连线：不能用 VPC ID 代替连接 ID，也不能用转发路由器 ID 直接代替路由表 ID。

### 已有资源与新建资源

- 新建资源在同栈声明，用 `Ref` / `Fn::GetAtt` 串联依赖：下游资源的必填 ID 属性用 `Ref` 连到上游资源；依赖创建结果的返回属性（如系统路由表 ID）用 `Fn::GetAtt` 获取。
- 接入已有的 CEN 实例、转发路由器、VPC 与交换机时，用无默认值的模板参数或同栈 `Ref` 引用其 ID，不再声明对应资源；参数已选定现有转发路由器时，不要再重复新建转发路由器。
- VPC 连接上已用 `TransitRouterId` 显式选定现有或同栈转发路由器后，`CenId` 不再需要，无条件补写属于冗余配置；仅用 `CenId` 定位或两者并存的写法，以目标资源类型的官方 schema 与实际需求为准。
- 新建转发路由器时 `CenId` 必填；普通单地域场景随当前 ROS 栈地域创建，无需额外指定地域属性。
- 本页的资源类型与属性约束只适用于本次涉及的资源，不得据此删除或改写模板中既有的非目标资源；命名保留与最小改动规则见「引用规则与逻辑 ID」与「属性最小化」。

## 资源与常用字段

字段层级以各 ROS 资源类型的 `Properties` 定义为准，不得凭字段名或 OpenAPI/SDK 参数名推断 ROS 嵌套层级；嵌套字段一律写明所属资源与完整属性路径，区分 `Properties` 直属属性、配置对象与列表项。下文未标注必填性的字段，其必填性、枚举与取值范围以目标资源类型的官方 schema 为准。

### ALIYUN::CEN::CenInstance（CEN 实例）

- `Properties.Name`：CEN 实例名称。
- 返回属性：`CenId`。输出实例主 ID 时可直接用 `Ref`。

### ALIYUN::CEN::TransitRouter（企业版转发路由器）

- `Properties.CenId`：必填，绑定所属 CEN 实例；同栈新建 CEN 时用 `Ref` 引用该资源。
- `Properties.TransitRouterName`、`Properties.TransitRouterDescription`：可选。
- 普通单地域场景不显式设置地域属性，随当前 ROS 栈地域创建；需要指定地域或跨地域组网时，先核对官方 schema 与相应文档。
- 返回属性：`TransitRouterId`、`SystemTransitRouterRouteTableId`。系统路由表随转发路由器自动创建，无须单独声明资源，用 `Fn::GetAtt` 获取 `SystemTransitRouterRouteTableId`；自定义路由表由 `ALIYUN::CEN::TransitRouterRouteTable` 单独创建。

### ALIYUN::CEN::TransitRouterVpcAttachment（企业版 VPC 连接）

把 VPC 接入指定转发路由器。常用属性：

| 属性路径 | 必填 | 说明 |
|----------|------|------|
| `Properties.TransitRouterId` | 条件必填 | 目标转发路由器（现有或同栈）；与 `CenId` 二选一用于定位，用 `TransitRouterId` 显式选定时不再无条件补 `CenId` |
| `Properties.VpcId` | 是 | 被接入的 VPC |
| `Properties.ZoneMappings` | 是 | 可用区与交换机映射列表，列表项为配置对象 |
| `Properties.ZoneMappings[i].ZoneId` | 是 | 可用区 ID |
| `Properties.ZoneMappings[i].VSwitchId` | 是 | 该可用区内、属于目标 VPC 的交换机 ID |
| `Properties.TransitRouterAttachmentName` | 否 | 连接名称 |
| `Properties.TransitRouterAttachmentDescription` | 否 | 连接描述 |

返回属性：`TransitRouterAttachmentId`。

`ZoneMappings` 的条件：

- 每项的 `ZoneId` 必须是转发路由器支持的可用区，`VSwitchId` 必须是同一可用区内、且属于 `Properties.VpcId` 指定 VPC 的交换机。
- 多可用区映射用于提高可用性，各项应落在**不同**可用区；用户给定可用区及其顺序时按该顺序列出，不要重排、去重或合并。
- 单个场景选定的可用区数量与具体取值由需求和该地域实际支持能力决定，不能推广为所有地域与可用区拓扑的固定要求。

方向与作用不同的行为开关（均为可选属性，仅在场景需要时显式设置），必须逐条对齐需求，不能凭名称相似推断：

| 属性路径 | 作用 |
|----------|------|
| `Properties.RouteTableAssociationEnabled` | 是否为该连接启用转发路由器默认路由表的关联转发（入向查表） |
| `Properties.RouteTablePropagationEnabled` | 是否让默认路由表学习（传播）该连接的路由 |
| `Properties.AutoCreateVpcRoute` | 在 VPC 侧自动添加指向转发路由器的路由 |
| `Properties.AutoPublishRouteEnabled` | 向 VPC 宣告路由，与上一条方向和作用不同 |

- `AutoCreateVpcRoute` 与 `AutoPublishRouteEnabled` 都作用于 VPC 路由，不要与转发路由器路由表的关联/传播混同。
- 显式创建自定义关联转发或传播关系时，按场景关闭不应使用的默认关联与默认传播，避免默认关系与自定义关系重复或冲突；不要为消除配置错误而强制删除已有路由或转发关系。
- 不得凭控制台措辞或字段名相似度推断 ROS 属性名；上表之外措辞相近的开关未经目标 schema 确认前不要写入模板。

### ALIYUN::CEN::TransitRouterRouteTable（自定义转发路由器路由表）

- `Properties.TransitRouterId`：必填，归属转发路由器。
- `Properties.TransitRouterRouteTableName`、`Properties.TransitRouterRouteTableDescription`：可选。
- 返回属性：`TransitRouterRouteTableId`。

### ALIYUN::CEN::TransitRouterRouteTableAssociation 与 ALIYUN::CEN::TransitRouterRouteTablePropagation

两个资源接受同一组连线属性，语义不同，可分别指向不同路由表：

- `Properties.TransitRouterAttachmentId`：目标连接 ID。
- `Properties.TransitRouterRouteTableId`：目标路由表 ID（系统表或自定义表）。
- Association 决定从该连接进入的流量在哪张转发路由器路由表查找下一跳；Propagation 决定目标路由表学习该连接的路由。

### ALIYUN::CEN::TransitRouterRouteEntry（转发路由器静态路由条目）

- `Properties.TransitRouterRouteTableId`：所属路由表，可为系统表或自定义表。
- `Properties.TransitRouterRouteEntryDestinationCidrBlock`：目标网段（前缀）。
- `Properties.TransitRouterRouteEntryNextHopType`：下一跳类型；通过 VPC 连接转发时取 `Attachment`。
- `Properties.TransitRouterRouteEntryNextHopId`：下一跳 ID，`NextHopType` 为 `Attachment` 时指向该连接的 `TransitRouterAttachmentId`。
- 返回属性：`TransitRouterRouteEntryId`。
- 转发路由器静态条目不替代 VPC 路由表配置、回程路由或路由传播；打通双向流量通常同时涉及转发路由器侧（关联、传播或静态条目）与 VPC 侧（VPC 路由条目或自动加路由开关），只配置一侧不构成完整通路，缺失时表现为单向不通。

## 条件约束

- 同地域：VPC 与转发路由器需在同一地域，且与 ROS 栈地域一致；跨地域互通需另建跨地域连接与带宽配置，见对应官方文档。
- 同账号：跨账号接入需另行授权与文档核对，不能沿用同账号属性组合。
- 路由表选择决定行为差异：使用系统路由表时，关联/传播通常由 VPC 连接上的开关控制；使用自定义路由表时需要显式的 Association、Propagation 或静态条目资源。

## 参数与 AssociationProperty

- 外部现有资源（CEN 实例、转发路由器、VPC、交换机）与地域相关取值（可用区）一律用无默认值的 `String` 参数暴露，由使用者在部署时选定，避免把具体 ID 写入模板。
- 常用选择器示例：`ALIYUN::CEN::Instance::CenId`、`ALIYUN::CEN::TransitRouter::TransitRouterId`、`ALIYUN::ECS::VPC::VPCId`、`ALIYUN::ECS::ZoneId`、`ALIYUN::VPC::VSwitch::VSwitchId`。选择器名称与资源类型名是不同体系，须分别核对，不要按资源类型名直接拼接选择器名。
- Metadata 键已明确、可直接使用的通用选择器：`ALIYUN::ECS::ZoneId`（`RegionId`）、`ALIYUN::ECS::VPC::VPCId`（`RegionId`）、`ALIYUN::VPC::VSwitch::VSwitchId`（`RegionId`、`ZoneId`、`VpcId`）。
- `ALIYUN::CEN::TransitRouter::TransitRouterId` 有效、未弃用、scope 为 `ROS`；支持的 `AssociationPropertyMetadata` 键为 `RegionId`（按地域过滤转发路由器）与 `CenId`（可选过滤条件，限定某 CEN 实例下的转发路由器）。模板未暴露 CEN 实例参数时仅提供 `RegionId` 即可，是否启用联动过滤按需求决定。
- 其余 CEN 侧选择器（如 `ALIYUN::CEN::Instance::CenId`）尚无可靠记录，写入模板前必须按「查询顺序与必要校验」核对其名称与 Metadata 键名；可用途径为本地选择器规格、ROS 文档检索或 `GetResourceType` 元数据，禁止调用云 API 时改用离线规格文件。
- `AssociationPropertyMetadata` 用于参数间联动过滤，取值可引用 ROS 伪参数（如 `${ALIYUN::Region}`）或同模板已声明参数（如 `${<交换机所属可用区参数>}`），使交换机候选值按地域、可用区与 VPC 过滤。联动过滤属可选增强，缺失不影响模板结构正确性。
- 参数、Label 与分组的通用写法见 [knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 引用规则与逻辑 ID

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` 与 `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀、调整大小写或用示例名称替代。本页不固化任何场景的具体 ID，不代表可以忽略当前用户的命名要求。
- `Ref` 的合法目标：本模板已声明的资源逻辑 ID、已声明的参数名、以及 ROS 支持的伪参数（如 `${ALIYUN::Region}`）。引用资源时返回其主标识（例如 CEN 实例返回 `CenId`、转发路由器返回 `TransitRouterId`）；输出资源主 ID 时通常用 `Ref` 即可。
- `Fn::GetAtt` 的合法目标：仅限本模板已声明资源的合法返回属性，写法为 `{"Fn::GetAtt": ["<资源逻辑 ID>", "<返回属性名>"]}`；参数与伪参数不是资源，不能作为 `Fn::GetAtt` 的第一个元素；返回属性名必须是该资源类型实际支持的属性（例如 VPC 连接的 `TransitRouterAttachmentId`、转发路由器的 `SystemTransitRouterRouteTableId`）。
- 两个运算符合法目标不同，不要合并成同一组规则：需要非主标识的返回属性时用 `Fn::GetAtt`，其余场景用 `Ref`。
- 结构示意（占位符，`Resources` 段内最短局部示例，不含任何具体 ID、名称或网段）：

```json
{
  "<连接逻辑 ID>": {
    "Type": "ALIYUN::CEN::TransitRouterVpcAttachment",
    "Properties": {
      "TransitRouterId": {"Ref": "<转发路由器参数名或资源逻辑 ID>"},
      "VpcId": {"Ref": "<VPC 参数名或资源逻辑 ID>"},
      "ZoneMappings": [
        {"ZoneId": {"Ref": "<可用区参数名>"}, "VSwitchId": {"Ref": "<交换机参数名>"}}
      ]
    }
  }
}
```

## 属性最小化

- 生成或修改业务模板时，只补充用户要求的属性、必填属性与当前场景的条件必填属性；不主动补齐可选属性的默认值。
- 本页介绍的可选能力（连接名称、描述、各类路由开关等）仅用于说明启用条件，不构成「默认都要写」的依据。
- 已有模板中用户指定但未在本次需求中提及的资源与属性应原样保留，只改动被要求的部分。
- 任务必需但本页未覆盖或可能存在版本差异的字段（名称、层级、枚举、取值范围），先查询目标资源类型的官方 ROS schema；无法确认时在交付说明中标注未确认，不要用相近名称或猜测值顶替。

## 易错差异

- 用 VPC ID 或转发路由器 ID 充当 `TransitRouterAttachmentId`：关联转发与传播的连线对象是连接，不是 VPC，也不是转发路由器。
- 把默认路由表的关联/传播开关当成自定义路由表方案：自定义表需要显式的 Association、Propagation 或静态条目资源。
- 把「自动添加 VPC 路由」「向 VPC 宣告路由」「转发路由器路由表学习」当作同一开关：三者分别对应 `AutoCreateVpcRoute`、`AutoPublishRouteEnabled` 与 `RouteTablePropagationEnabled`。
- 在已用 `TransitRouterId` 选定转发路由器时再无条件添加 `CenId`，或用基础版接入资源替代企业版 VPC 连接。
- `ZoneMappings` 列表项缺少交换机、可用区与交换机不同区、或交换机不属于目标 VPC；把列表项当成顶层平铺属性。
- 只写转发路由器侧路由而忽略 VPC 侧回程路由，导致校验通过但流量单向不通。
- 把某一场景的可用区数量、地域、账号关系当作产品固定约束。

## 查询顺序与必要校验

字段无法确认时的查询顺序：

1. 先读本地知识页：本页与上方导航页；需要定位时用 grep/glob 在 `knowledge://` 下按资源类型名检索。
2. 需要确认属性名、必填性、类型、枚举或返回属性时，用 `aliyun_api_doc`（`product=ROS`、`action=GetResourceType`）获取目标资源类型的官方 schema。
3. 任务禁止调用云 API（含 `GetResourceType` 等元数据查询），或接口经第 4 条重试后仍不可用时，不要发起云端核对，也不要因此反复权衡；`AssociationProperty` 选择器名称与 Metadata 键名改用 iac-code 源码树内随包冻结的规格文件离线核验：
   - 文件按仓库相对路径定位（挂载根因环境而异，按文件名查找）：`src/iac_code/tools/cloud/aliyun/ros_validation/data/ros_association_property_specs.json` 记录选择器有效性、`deprecated` 与 `scope`；`src/iac_code/resource_selector/` 下的 `ore-capabilities.json` 记录各选择器支持的 `metadataKeys`，`profiles.py` 为选择器清单。可用 grep 按选择器名或资源类型名定位。
   - 读取本地文件不属于云 API 调用；这些文件只用于选择器名称与 Metadata 键核验，不替代资源属性的官方 schema。
   - 本地未覆盖的字段在交付说明中标注未经官方 schema 确认即可，模板结构正确性仍按本页与官方资源说明核对。
4. `GetResourceType` 提示元数据暂时不可用时，按提示原样重试一次；仍失败则在交付说明中报告临时故障并标注哪些字段未经 schema 确认，不要判定该 API 或资源类型不受支持，也不要连续多次重试。
5. 离线环境下 `aliyun_doc_search` 与 `web_fetch` 可能因域名解析失败而不可用，属环境限制，重复重试无意义；以本地知识页与随包官方文档为准，未覆盖字段明确标注需核对官方 schema，不要凭记忆补属性名。

交付前核对清单：

- 语法与结构：`ROSTemplateFormatVersion`、`Parameters`、`Resources`、`Outputs` 结构合法，JSON/YAML 可解析（JSON 可用 `python3 -m json.tool`）。
- 字段核对：资源类型名、`Properties` 属性名、枚举取值（如 `TransitRouterRouteEntryNextHopType` 的 `Attachment`）、返回属性名、`ZoneMappings` 等嵌套路径逐项与官方 ROS 资源说明一致。
- 引用核对：`Ref` 的目标为模板内已声明资源、已声明参数或 ROS 伪参数；`Fn::GetAtt` 仅限模板内已声明资源的合法返回属性；连线目标类型匹配，逻辑 ID 与用户指定完全一致；无默认值参数确认由使用方提供。
- 关系核对：连接、路由表、关联、传播、静态条目的 ID 连线闭合，同地域与同账号前提成立。
- 未覆盖字段与版本差异（含新增开关、废弃属性、地域可用性变化）在需要写入模板时以当时的官方 schema 为准。
- 离线校验通过只代表模板结构与语法可解析，不代表云上库存、可用区能力、网段冲突、权限、配额、费用、回程路由与流量可达性已验证，也不代表部署成功；涉及真实部署时需另行确认目标地域的库存、配额与权限。

## 官方来源

以下为阿里云 ROS 资源说明官方页面，字段标识与返回属性以此为准（URL 仅记录出处，来自冻结 iac-code 随包官方文档索引，离线使用时不需要网络访问）：

- `ALIYUN::CEN::CenInstance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb
- `ALIYUN::CEN::TransitRouter`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18
- `ALIYUN::CEN::TransitRouterVpcAttachment`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903
- `ALIYUN::CEN::TransitRouterRouteTable`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable#concept-e28048e
- `ALIYUN::CEN::TransitRouterRouteTableAssociation`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetableassociation#concept-b32f2bd
- `ALIYUN::CEN::TransitRouterRouteTablePropagation`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetablepropagation#concept-46df033
- `ALIYUN::CEN::TransitRouterRouteEntry`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry#concept-94f51e4
