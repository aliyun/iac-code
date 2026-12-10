# 历史资料核对稿

以下各来源保留各自的完整正文，供整合文档时逐项核对。

## 来源 `main@b719688426a6`

# 云存储网关（Cloud Storage Gateway）ROS 资源参考

本页 Wiki 读取路径：`knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md`。覆盖阿里云 ROS 资源 `ALIYUN::CloudStorageGateway::Gateway` 与数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`，用于生成或复核原生 ROS 模板。字段依据随附离线官方摘要（ROS 资源目录 / GetResourceType 属性摘要）与「官方来源」章节所列链接；摘要截断处已逐处标注，启用前须查询目标官方 schema，不得猜测取值。本页仅支撑模板编写与离线校验，不宣称云端库存、权限、部署或运行时健康已验证；数据源查询的 StorageBundle 是否真实存在只能在部署时确认。

## 导航

- 资源与数据源速查、资源关系与典型场景（先查已有 StorageBundle，再声明 Gateway）
- Gateway 必填、可选与条件必填属性
- StorageBundle 数据源输入与输出
- 模板示例（占位符最短局部）
- 引用与命名通用规则
- 易错点与必要校验
- 查询顺序与重试、官方来源

## 官方来源

- Gateway 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway
- StorageBundle 数据源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle
- 字段类型、必填性、枚举与范围来自随附离线官方摘要；URL 仅记录出处，不需要网络访问。摘要中被截断的描述见「查询顺序与重试」，启用前须查官方 schema 确认。

## 资源与数据源速查

| 类型 | 用途 | 必填属性（Properties 下） | 可用输出属性（Fn::GetAtt） |
| --- | --- | --- | --- |
| `ALIYUN::CloudStorageGateway::Gateway` | 创建网关 | `Category`、`Location`、`Name`、`Type` | `GatewayId` |
| `DATASOURCE::CloudStorageGateway::StorageBundle` | 查询已有网关集群（只读，不创建资源，目标集群须已存在） | `StorageBundleId` | `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName` |

## 资源关系与典型场景

- 数据源用于查询**已有**网关集群：输入 `Properties.StorageBundleId`（必填）由调用方提供已知集群 ID，查询结果经输出属性暴露；本页不覆盖集群创建类资源，需要时查询官方资源目录。
- Gateway 的 `Properties.StorageBundleId` 虽标记可选，但为**条件必填**：未指定 `Properties.ResourceRegionId` 时必须指定 `Properties.StorageBundleId`。
- 典型编排：同一模板 `Resources` 中先声明数据源查询已有 StorageBundle，再声明 Gateway，让 Gateway 的 `Properties.StorageBundleId` 通过 `Fn::GetAtt` 引用数据源的 `StorageBundleId` 输出，形成隐式依赖（先查询、后创建）；集群 ID 也可由调用方参数经 `Ref` 直接提供。引用表达式：`{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}`。
- 数据源输出属性经 `Fn::GetAtt` 获取，不属于 `Properties`，可用于 `Outputs` 或其他资源属性，合法属性清单见上表。
- 条件化启用/跳过：需要按参数取值启用或跳过资源/输出时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数 `{"Ref": "<参数名>"}`，第二操作数为对应字面值），并在资源或输出上写 `"Condition": "<条件名>"`。输出引用被条件化的资源时，应为输出设置相同条件，避免条件不成立时引用未创建的资源。用户要求为每个取值定义条件时，须逐一声明全部条件，包括未挂到任何资源或输出的条件，不得只声明被引用的条件。

## ALIYUN::CloudStorageGateway::Gateway 属性约束

以下字段均为该资源 `Properties` 下的顶层属性，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

必填属性（均为 string，模板中需显式提供）：

- `Properties.Category`：网关类别。官方描述给出默认值 `Cloud`；摘要未枚举 AllowedValues，其他取值需查官方 schema。必填属性按用户输入显式写入或引用参数，不擅自代填默认值。
- `Properties.Location`：网关位置。AllowedValues：`Cloud`、`On_Premise`（逐字一致，注意下划线）。
- `Properties.Name`：网关名称。须以字母或中文字符开头；摘要含 60 字符的长度约束且文本截断（最小长度与允许字符集未完整给出），完整命名规则以官方文档为准。
- `Properties.Type`：网关类型。AllowedValues：`File`、`Iscsi`（大小写逐字一致）。

可选属性（仅介绍能力与启用条件，生成模板时不主动补写）：

- `Properties.Description`（string）：网关描述，Length Min 0、Max 255。
- `Properties.GatewayClass`（string）：网关规格。本地（数据中心）网关可忽略；云上部署的要求与取值在摘要中截断，规格枚举必须查官方 schema，不得猜测。
- `Properties.PostPaid`（boolean）：`true` 按量付费，`false` 包年包月（订阅）；官方默认 `false`。
- `Properties.PublicNetworkBandwidth`（integer）：公网带宽，Range Min 5、Max 200；仅云网关支持，本地网关可忽略；其余配置前提在摘要中截断。
- `Properties.ReleaseAfterExpiration`（boolean）：包年包月到期后是否释放网关；`true` 自动释放，`false` 的完整语义在摘要中截断，以官方文档为准。
- `Properties.ResourceRegionId`（string）：资源所在地域 ID；与 `StorageBundleId` 存在上述条件必填关系。
- `Properties.StorageBundleId`（string）：网关集群 ID。条件必填：未指定 `ResourceRegionId` 时必须指定；可引用数据源输出。
- `Properties.VSwitchId`（string）：交换机 ID。本地网关可忽略；摘要含「vSwitch 必须位于同一…」的截断约束，启用前查官方 schema 确认完整网络/地域要求。
- `Properties.SecondaryVSwitchId`（string）：备用交换机 ID。
- `Properties.UntrustedEnvId`（string）：非可信环境 ID。
- `Properties.UntrustedEnvInstanceType`（string）：非可信环境实例规格；摘要未提供枚举，需要时查官方 schema。

输出：`Fn::GetAtt` 可取 `GatewayId`。

## DATASOURCE::CloudStorageGateway::StorageBundle 属性与输出

输入字段均为该数据源资源 `Properties` 下的顶层属性：

- `Properties.StorageBundleId`（string，必填）：要查询的已有网关集群 ID，由调用方提供。
- `Properties.RefreshOptions`（string，可选）：栈更新时数据源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源（描述截断），`Always` 的完整说明摘要未给出，完整语义见官方文档。

输出属性（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。输出类型摘要未提供，不得猜测，需要时查官方 schema。

注意：`StorageBundleId` 既是必填输入也是输出属性；输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，二者层级不同，输出同名不代表可省略输入。

## 模板示例（占位符，最短局部）

下例为 `Resources` 节选，演示「数据源查询已有 StorageBundle → Gateway 引用其输出」的依赖与引用方式。逻辑 ID、参数名均为占位符，实际编写时替换为用户指定名称并逐字保留；被 `Ref` 引用的参数须在模板 `Parameters` 中声明。示例仅含必填与条件必填属性，不代填可选默认值，仅证明 JSON 语法与引用结构，不证明可部署；云网关的 `VSwitchId` 等网络参数实际使用前须按官方约束补齐。

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudStorageGateway::StorageBundle",
    "Properties": {
      "StorageBundleId": {"Ref": "<集群ID参数>"}
    }
  },
  "<网关逻辑ID>": {
    "Type": "ALIYUN::CloudStorageGateway::Gateway",
    "Properties": {
      "Category": {"Ref": "<类别参数>"},
      "Location": {"Ref": "<位置参数>"},
      "Name": {"Ref": "<名称参数>"},
      "Type": {"Ref": "<类型参数>"},
      "StorageBundleId": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}
    }
  }
}
```

输出网关 ID 的表达式：`{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}`。示例因「查询已有集群」场景写入 `StorageBundleId`；实际模板按用户要求与必填/条件必填约束补充属性，用户明确限定清单时以用户清单为准（见「引用与命名通用规则」）。

## 引用与命名通用规则

- **逻辑 ID 逐字保留**：用户明确指定的资源逻辑 ID 必须原样保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页不固化任何具体场景 ID，示例中的逻辑 ID 仅为占位符，不构成默认命名。
- **Ref 与 Fn::GetAtt 合法目标分别说明，不得合并**：
  - `Ref`：可引用已声明资源、已声明参数，或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
  - `Fn::GetAtt`：只能获取**已声明资源**（含数据源资源）的合法输出属性，不能把参数或伪参数当作被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
- **属性补充范围与用户清单优先**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力仅在写明启用条件时介绍与使用。用户明确指定的资源模式、版本或规格应落实到对应 ROS 属性并显式写入，即使等于服务默认值。用户明确限定资源、参数或属性清单时，逐项按用户清单落实，不擅自增删属性、参数或资源；用户要求参数全部由调用方提供（即必填参数）时，参数定义不写 `Default`：ROS 参数的必填性由「不提供 `Default`」表达，调用方必须传值；不要为此另行添加 `Required` 等未经官方 schema 或通用参数规范确认的参数键。若官方条件必填约束与用户清单冲突（如 Gateway 既未含 `ResourceRegionId` 也未含 `StorageBundleId`），模板仍按用户清单交付，并在交付说明中提示该部署期约束未满足；不得静默添加未授权字段，也不得据此宣称模板可部署。
- **保留既有内容**：产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动的部分必须保留。
- **未确认字段**：任务必需但摘要未确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；无法确认时明确说明，不写未经核实的参数取值、产品范围或云端部署结果。

## 易错点与必要校验

易错差异：

- 枚举逐字一致：`On_Premise`（下划线）、`Iscsi`（大小写）、`Always`/`Never`；写错大小写或分隔符会导致校验失败。
- `Gateway.Properties.StorageBundleId` 是「可选但条件必填」（无 `ResourceRegionId` 时必填）；数据源的 `StorageBundleId` 恒必填。JSON 可解析不代表满足该约束，需逐项核对。
- `Location` 决定可选字段适用性：`On_Premise` 时 `PublicNetworkBandwidth` 不适用、`GatewayClass`/`VSwitchId` 可忽略；`Cloud` 时 `PublicNetworkBandwidth` 范围 5–200。
- `Category` 文档虽给默认值 `Cloud`，仍属必填，应显式写入；`PostPaid` 默认 `false` 属可选，不主动补。
- `Fn::GetAtt` 属性名必须来自官方输出清单：Gateway 仅 `GatewayId`；数据源为 `CreateTime`/`Description`/`StorageBundleId`/`StorageBundleName`。
- 通用参数元数据（`AssociationProperty`、`Label` 等）按通用模板参数规范编写，见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。本页离线摘要未给两类资源提供产品级 `AssociationProperty` 取值，不得臆造产品特定的关联值。通用规范「所有参数必须添加 `AssociationProperty`」与取值未确认冲突时按此决断：先查官方 schema/文档确认产品级取值；查询临时失败且重试一次后仍不可用时，省略 `AssociationProperty`，保留 `Label` 与 `ParameterGroups` 分组，并在交付说明中注明产品级关联值未确认；省略该控制台元数据不影响 JSON 语法与引用结构的离线检查，不得为凑齐元数据而编造取值。
- 参数级 `AllowedValues` 区分两种来源：用户明确指定某参数的取值列表时（含自定义选择类参数，其取值并非产品属性枚举），按用户给出的取值与顺序逐字写入，不增删、不改名，不受下句「仅官方枚举」限制；自行主动添加的 `AllowedValues` 属可选增强，仅可复用官方已给出的属性枚举（如 `Location` 的 `Cloud`/`On_Premise`、`Type` 的 `File`/`Iscsi`），官方未枚举取值的属性（如 `Category`）不得编造参数级取值列表。用户未要求且参数全部由调用方提供时可不写 `AllowedValues`，避免对调用方取值施加额外约束。

必要离线检查（逐项核对）：

1. 模板 JSON 语法可解析；完整模板的 `ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 必填属性齐全；属性名、类型、枚举（`Location`、`Type`、`RefreshOptions`）、范围（`PublicNetworkBandwidth` 5–200）、长度（`Description` 0–255）符合官方 schema，枚举拼写精确。
3. Gateway 未写 `ResourceRegionId` 时，检查 `StorageBundleId` 已提供；若用户明确限定的属性/参数清单排除了该字段，按用户清单交付，并在交付说明中提示此部署期约束未满足（见「引用与命名通用规则」）。
4. 引用表达式：`Ref` 目标为已声明资源/参数/支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其可用输出列表中；用户指定逻辑 ID 逐字保留。
5. 资源/输出上的 `Condition` 名称已在 `Conditions` 中声明；引用被条件化资源属性的表达式应置于匹配的条件下；用户要求声明的条件全部存在（含未被引用的条件）。
6. 若环境未提供 `aliyun_api`/`ros_stack` 在线工具，`ValidateTemplate` 无法执行：完成本节离线检查，并在交付说明中注明未做在线校验。离线校验只证明语法与引用正确，不等同于云端验证：库存、权限、部署与运行时健康未经部署验证，不得宣称已验证。

## 查询顺序与重试

1. 先读本页与随任务提供的离线官方摘要，直接取用已核实的字段与约束。
2. 字段未覆盖、说明截断或版本存疑时，先查官方 schema 与文档，确认后再写入模板：资源 schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；若环境未提供 `aliyun_api`、只有 API 元数据/文档工具 `aliyun_api_doc`，改用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")`。文档搜索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够时再用 `web_fetch` 获取完整官方文档。
3. 元数据查询（如 `GetResourceType`）返回「临时不可用」时，短暂等待后重试同一调用一次；仍失败则报告临时故障，不得据此判定 API 或资源类型不受支持。
4. 文档搜索出现网络/DNS 临时错误（如 name resolution 失败）时同样至多重试一次，优先使用已提供的离线官方产品知识，避免重复无效搜索；仍失败则按已核实来源编写并显式标注未确认项，不臆造取值。
5. 摘要中被截断、启用前须查官方 schema/文档确认的字段：`Name` 完整命名规则、`Category` 允许值、`GatewayClass` 云上取值、`VSwitchId` 的「同一…」网络约束、`ReleaseAfterExpiration` 的 `false` 语义、`PublicNetworkBandwidth` 其余配置说明、`RefreshOptions` 的完整语义、数据源输出属性类型。

---

## 来源 `improve/ros/6cdc7921cd8f488fbff1@4a4f19b47b3a`

# 云存储网关（Cloud Storage Gateway）

云存储网关（CSG）是可在阿里云上或用户本地数据中心部署的软网关，以对象存储 OSS 为后端存储，向云上和云下应用提供标准 NFS/SMB 文件服务和 iSCSI 块存储服务，让应用像操作本地文件夹和磁盘一样使用 OSS 资源（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品文档首页](https://help.aliyun.com/zh/csg/)）。适合想把 OSS 接入现有文件/块存储工作流、又不想改造应用协议的场景。

## ROS 资源与核心选型

本产品编排涉及两类 ROS 资源，先按业务问题做选择，再查对应专题：

- **创建网关**：`ALIYUN::CloudStorageGateway::Gateway`，创建成功后经 `Fn::GetAtt` 取 `GatewayId`。部署位置（云上/本地）、服务类型（文件/块）、计费、网络接入等决策见[网关部署选型与配置](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)）。
- **复用已有网关集群**：`DATASOURCE::CloudStorageGateway::StorageBundle` 只读查询已存在的集群（StorageBundle），不创建资源；Gateway 加入哪个集群、集群 ID 由参数直供还是同栈查询，见[复用已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)（[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)）。

| 业务问题 | 决策要点 |
| --- | --- |
| 网关部署在哪 | `Location` 取 `Cloud`（云上）或 `On_Premise`（本地数据中心）；本地网关可忽略规格与交换机等云上字段 |
| 提供什么服务 | `Type` 取 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），按应用访问协议选择 |
| 加入哪个集群 | 复用已有集群时给 `StorageBundleId`；不提供 `ResourceRegionId` 时 `StorageBundleId` 为条件必填 |
| 怎么计费 | `PostPaid` 默认 `false`（包年包月），`true` 为按量付费；属可选项，按需显式设置 |

## 关键约束

- Gateway 必填属性为 `Category`、`Location`、`Name`、`Type`。`Category` 文档虽给默认值 `Cloud`，仍属必填，须显式写入或引用参数，不得省略。
- 枚举逐字一致：`Location` 为 `Cloud`/`On_Premise`（注意下划线），`Type` 为 `File`/`Iscsi`（注意大小写）。`Category` 的完整允许取值官方摘要未枚举，以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway) 为准，不得臆造。
- 云上与本地字段适用性不同：`GatewayClass`、`VSwitchId`、`PublicNetworkBandwidth` 面向云网关；本地（数据中心）网关可忽略或不适用于这些字段。
- 数据源的 `StorageBundleId` 是恒必填输入；Gateway 的同名属性是条件必填，两处规则不同，详见专题。

## 易错边界

- 模板 JSON 可解析不等于可部署：必填/条件必填、枚举拼写、集群与交换机是否真实存在，都要在部署前逐项核对；数据源目标集群是否存在只能在部署时确认。
- 官方摘要中被截断的字段（`Name` 完整命名规则、`GatewayClass` 云上取值、`VSwitchId` 网络位置约束、`ReleaseAfterExpiration` 的 `false` 语义、`RefreshOptions` 的 `Always` 语义等）在上文对应专题中标注了查询入口，启用前查官方 schema/文档确认，不据摘录推断完整约束。
- `Fn::GetAtt` 只能取官方输出清单中的属性：Gateway 仅 `GatewayId`；数据源为 `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。
- 通用 ROS 模板参数元数据写法（`AssociationProperty`、`Label` 等）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；本产品官方摘要未给出产品级关联取值，不得编造。


---

## 来源 `improve/ros/7f0e601d84914d1e8560@a9eff602f542`

# 云存储网关（Cloud Storage Gateway）

云存储网关（CSG）是可部署在用户本地数据中心和阿里云上的软网关，以对象存储 OSS 为后端存储，为云上和云下应用提供标准 NFS/SMB 文件服务与 iSCSI 块存储，让应用像操作本地文件夹和磁盘一样使用 OSS 资源（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品主页](https://help.aliyun.com/zh/csg/)）。

本页覆盖 ROS 资源 `ALIYUN::CloudStorageGateway::Gateway`（创建网关）与数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（查询已有网关集群，只读），用于编写与复核原生 ROS 模板；网关集群的新建与列表查询、网关日志投递见对应专题。

## 核心选型

- **部署位置**：`Location` 取 `Cloud`（云上）或 `On_Premise`（本地数据中心），逐字一致；位置决定规格、网络与带宽字段的适用性，判断见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。
- **服务类型**：`Type` 取 `File`（文件网关）或 `Iscsi`（块网关），逐字一致。
- **网关集群来源**：复用已有集群用数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（调用方提供已知集群 ID）；同栈新建集群用创建资源 `ALIYUN::CloudStorageGateway::StorageBundle`；筛选集群列表用 `DATASOURCE::CloudStorageGateway::StorageBundles`。三者是不同资源类型，输入与输出清单不得混用，字段约束与引用见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。
- **日志投递**：为既有网关启用日志用创建资源 `ALIYUN::CloudStorageGateway::GatewayLogging`（不创建网关，日志目标为日志服务 SLS 的 project/logstore 名称），见[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)。

## 关键约束

- Gateway 必填属性：`Category`、`Location`、`Name`、`Type`（均 string）。`Category` 官方默认 `Cloud`，但仍必填，须显式写入或引用参数。
- Gateway 的 `StorageBundleId` 在 schema 中标记可选，实为**条件必填**：未指定 `ResourceRegionId` 时必须指定。
- 数据源的 `StorageBundleId` 恒必填；数据源只读、不创建集群，目标集群须已存在，是否真实存在只能在部署时确认。
- 枚举逐字一致：`On_Premise`（下划线）、`Iscsi`（大小写）、单数数据源 `RefreshOptions` 的 `Always`/`Never`。
- 生成范围：只写用户要求、必填与条件必填的属性，不主动补写可选默认值；用户指定的逻辑 ID、取值列表与属性清单逐字保留，用户明确指定的模式或规格即使等于默认值也显式写入；用户明确限定清单时逐项落实、不擅自增删，也不删除既有非目标资源。
- 用户要求参数全部由调用方提供时，参数定义不写 `Default`（ROS 参数的必填性由此表达），不添加 `Required` 等未经官方 schema 或通用参数规范确认的键。
- 离线核对只证明 JSON 语法、引用与 schema 约束；库存、权限、部署与运行时健康未经部署验证，不得宣称已验证。

## 资源指引与专题

- Gateway 的位置驱动配置、命名、计费与带宽、集群依赖、最短片段与易错点：[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway
- 数据源输入输出、刷新策略、复用/新建/列表选型、依赖编排与条件控制：[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle
- 网关日志的必填输入、SLS 前置条件与返回值边界：[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging

## 查询顺序与重试

1. 先读本页、专题与随任务提供的离线官方摘要，直接取用已核实的字段与约束，不重复搜索已确认内容。
2. 字段未覆盖、说明截断或版本存疑时查官方 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；环境只提供文档工具时改用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")`；文档搜索用 `aliyun_doc_search`（ROS 传 `category_id=28850`），摘要不够时再用 `web_fetch` 获取完整官方文档。
3. 元数据查询或文档搜索遇到「临时不可用」、网络/DNS 错误时，短暂等待后至多重试同一调用一次；仍失败则报告临时故障，优先使用离线已核实来源并显式标注未确认项，不臆造取值，也不据此判定 API 或资源类型不受支持。
4. 参数元数据：本产品离线摘要未给出这些资源的产品级 `AssociationProperty` 取值，不得臆造；通用参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。通用规范要求该元数据而取值经查询（含一次重试）仍无法确认时，省略 `AssociationProperty`，保留 `Label` 与 `ParameterGroups`，并在交付说明中注明未确认；省略该控制台元数据不影响语法与引用结构的离线检查。
5. 环境未提供 `aliyun_api`/`ros_stack` 在线工具时无法执行 `ValidateTemplate`：完成离线核对（必填齐全、枚举/范围/长度、条件必填依赖、`Ref`/`Fn::GetAtt` 目标合法、`Condition` 已声明），并在交付说明中注明未做在线校验。


---
