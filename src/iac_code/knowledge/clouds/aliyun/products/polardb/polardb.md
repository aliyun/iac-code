# 云原生数据库 PolarDB

页面路径：`knowledge://clouds/aliyun/products/polardb/polardb.md`。

适用说明：本页面向 ROS（`ROSTemplateFormatVersion: 2015-09-01`）模板生成与离线校验，按 PolarDB for MySQL 的常用资源组织可复用知识，覆盖集群新建与复用、网络归属、数据库与账号权限、端点与连接地址。资源类型、属性名、枚举与嵌套层级以目标官方 ROS Schema 为准；本页未覆盖的字段、引擎/版本差异与条件必填项，应在生成前查询文末官方来源确认，不得凭字段名或 API/SDK 参数推断 ROS 层级。可用区库存、引擎支持、交换机归属、网络连通性、权限与部署结果由部署方核对，本页不宣称已验证。

## 快速导航

- ROS 模板结构与校验流程：knowledge://clouds/aliyun/products/ros/ros-template.md
- 参数规范（AssociationProperty、NoEcho、联动过滤）：knowledge://clouds/aliyun/products/ros/template-parameters.md
- ROS 资源查询与错误处理：knowledge://clouds/aliyun/products/ros/ros.md
- VPC 与交换机产品页：knowledge://clouds/aliyun/products/vpc/vpc.md
- 产品索引：knowledge://clouds/aliyun/products/index.md

## 资源关系与归属

- 集群（`ALIYUN::POLARDB::DBCluster`）是根资源，部署在指定 VPC 与交换机内：`VPCId` 指向 VPC，`VSwitchId` 指向该 VPC 内的交换机；复用已有网络时，两者引用同一网络中的输入。本页所列 PolarDB 资源不自行创建 VPC，网络须由已有资源或参数提供。
- 账号（`ALIYUN::POLARDB::Account`）、数据库（`ALIYUN::POLARDB::Database`）、自定义端点（`ALIYUN::POLARDB::DBClusterEndpoint`）通过各自 `Properties` 下的 `DBClusterId` 归属到集群；该值可引用同栈集群资源，也可引用已有集群 ID 参数。
- 连接地址资源（`ALIYUN::POLARDB::DBClusterEndpointAddress`）通过 `DBClusterId` 与 `DBEndpointId` 归属到集群下的某个端点。
- 数据库对账号的授权由 `Database` 的 `AccountName`、`AccountPrivilege` 表达，不是独立资源。
- 访问链路：网络（VPC/交换机）→ IP 白名单（`SecurityIPList`）→ 账号与数据库权限 → 连接地址。公网地址本身不授予数据库访问权限。

## 新建集群：ALIYUN::POLARDB::DBCluster

下列常用属性均直接位于资源 `Properties` 下，无额外配置对象或列表嵌套：

| 属性 | 类型 | 说明与条件 |
| --- | --- | --- |
| `DBType` | String | 数据库引擎，如 `MySQL`；其他引擎与版本组合以官方 Schema 为准 |
| `DBVersion` | String | 引擎版本，必须写成字符串（如 `"<版本号>"`），不得写成数字；可用取值随引擎与地域变化，生成前查官方 Schema |
| `DBNodeClass` | String | 节点规格；规格可用性受可用区库存影响，由部署方核对 |
| `PayType` | String | 付费方式；`Postpaid` 按量付费、`Prepaid` 包年包月，`Prepaid` 的周期、续费等条件必填字段以官方 Schema 为准 |
| `DBClusterNetworkType` | String | 网络类型；VPC 网络取 `VPC` |
| `VPCId` | String | 集群所属 VPC。注意属性名为 `VPCId`（VPC 全大写）；个别资料写作 VpcId，生成前以官方 ROS Schema 为准 |
| `VSwitchId` | String | 集群所属交换机，必须与 `VPCId` 属于同一 VPC；未显式指定可用区时由所选交换机隐式确定，归属与可用区由部署方核对 |
| `SecurityIPList` | String | IP 白名单，应限制为实际应用网段，避免过宽放行 |
| `ZoneId` | String | 可选，可用区；库存由部署方核对 |

可引用的返回属性（`Fn::GetAtt`，目标为已声明的集群资源）：`DBClusterId`（集群 ID）、`PrimaryConnectionString`（主连接地址）、`ClusterConnectionString`（集群连接地址）、`ClusterEndpointId`（集群端点 ID）。

最短局部示例（占位符示意，非完整模板）：

```json
{
  "Resources": {
    "<用户指定的集群逻辑ID>": {
      "Type": "ALIYUN::POLARDB::DBCluster",
      "Properties": {
        "DBType": "MySQL",
        "DBVersion": "<引擎版本>",
        "DBNodeClass": "<节点规格>",
        "PayType": "Postpaid",
        "DBClusterNetworkType": "VPC",
        "VPCId": { "Ref": "<VPC参数或资源逻辑ID>" },
        "VSwitchId": { "Ref": "<交换机参数或资源逻辑ID>" },
        "SecurityIPList": "<客户端网段>"
      }
    }
  }
}
```

- 仅写用户要求、必填或条件必填的属性，不主动补齐可选默认值；节点数量等可选能力按需启用，具体字段查官方 Schema。

## 复用已有集群

- 已有集群可直接作为参数复用：集群 ID 以无默认值的 `String` 参数传入，参数级 `AssociationProperty` 设为 `ALIYUN::POLARDB::DBCluster::DBClusterId`（控制台选择器），可配 `AssociationPropertyMetadata` 的 `RegionId`（如 `"${ALIYUN::Region}"`）。`Account`、`Database`、`DBClusterEndpoint` 等的 `DBClusterId` 通过 `Ref` 引用该参数；此时不新建 `DBCluster` 资源。
- `AssociationProperty` / `AssociationPropertyMetadata` 是参数（`Parameters.<参数名>`）级字段，不是资源 `Properties`。
- 新建集群时，引擎、版本、规格、网络与白名单写入 `DBCluster` 的 `Properties`；复用已有集群时，这些配置属于已有集群，不在模板中重复声明。
- 已有集群的引擎、版本、规格与网络归属由用户或部署方确认，离线无法核实。

## 账号：ALIYUN::POLARDB::Account

常用属性（`Properties` 下）：

- `DBClusterId`：所属集群。
- `AccountName`：账号名。
- `AccountPassword`：账号口令；应通过受保护的参数输入传递，对应参数设置 `NoEcho: true`，避免回显与明文记录，不得写入 `Outputs`。
- `AccountType`：按权限要求选择；普通账号用 `Normal`，默认值为 `Super`（高权限）。不需要高权限时应显式写 `Normal`，不应依赖默认值隐式授予高权限。

本资源没有可用于 `Fn::GetAtt` 的返回属性。

## 数据库与授权：ALIYUN::POLARDB::Database

常用属性（`Properties` 下）：

- `DBClusterId`、`DBName`、`CharacterSetName`：必填；字符集取值查官方 Schema。
- `AccountName` 与 `AccountPrivilege`：可选，为已有或同栈的普通账号授权；常见权限 `ReadOnly`、`ReadWrite`，其余取值查官方 Schema；授权对象应为 `Normal` 账号。

条件约束：

- 同栈中 `Database` 授权与 `Account` 使用同一用户名参数时，`Database` 必须通过 `DependsOn` 依赖该 `Account`，使授权等待账号创建完成。
- 本资源没有可用于 `Fn::GetAtt` 的返回属性，不要对其取属性。

## 端点与连接地址

### 端点概念与归属

- PolarDB 集群的连接地址分集群地址、主地址与自定义地址等端点；端点标识（`DBEndpointId`）与连接地址（`ConnectionString`）是不同概念与不同返回属性，勿混用。

### 自定义端点：ALIYUN::POLARDB::DBClusterEndpoint

- 常用属性（`Properties` 下）：`DBClusterId`、`EndpointType`（自定义取 `Custom`）、`ReadWriteMode`（读写模式，只读场景取 `ReadOnly`）、`AutoAddNewNodes`（是否自动纳入新增节点，`Enable` 表示自动纳入）。完整枚举、默认值与其他端点类型以官方 Schema 为准。
- 可引用返回属性（`Fn::GetAtt`）：端点标识 `DBEndpointId`、连接地址 `ConnectionString`；输出内网连接地址与端点 ID 时分别取这两个属性。
- 常见组合：在已有集群上建内网只读自定义端点（属性取值见上，`AutoAddNewNodes` 按需）；`DBClusterId` 用 `Ref` 指向集群 ID 参数，不创建公网地址资源、不改动现有网络。最短局部结构示例（占位符，非具体命名；仅示意端点与其两个输出的引用关系）：

```json
{
  "Resources": {
    "<端点逻辑ID>": {
      "Type": "ALIYUN::POLARDB::DBClusterEndpoint",
      "Properties": {
        "DBClusterId": { "Ref": "<集群ID参数>" },
        "EndpointType": "Custom",
        "ReadWriteMode": "ReadOnly",
        "AutoAddNewNodes": "Enable"
      }
    }
  },
  "Outputs": {
    "<连接地址输出>": { "Value": { "Fn::GetAtt": ["<端点逻辑ID>", "ConnectionString"] } },
    "<端点ID输出>": { "Value": { "Fn::GetAtt": ["<端点逻辑ID>", "DBEndpointId"] } }
  }
}
```

### 公网/私网地址：ALIYUN::POLARDB::DBClusterEndpointAddress

- 显式申请或管理公网地址：`DBClusterId`、`DBEndpointId`、`NetType=Public`；可用 `ConnectionStringPrefix` 自定义前缀；返回属性 `ConnectionString` 可被 `Fn::GetAtt` 引用。
- `NetType=Private` 用于变更已有私网地址，不能当作创建公网连接的写法。
- 仅需内网访问的场景不分配公网地址即可（场景选择，非产品全局限制）。
- 外网地址本身不授予数据库访问权限；连接仍需账号、白名单与网络策略配合。

## 易错差异

- 自定义端点类型是 `ALIYUN::POLARDB::DBClusterEndpoint`，勿凭记忆改用相近但未经核对的类型名。
- `DBEndpointId`（端点标识）≠ `ConnectionString`（连接地址）。
- `NetType=Public` 用于创建/管理公网地址；`NetType=Private` 仅变更已有私网地址。
- `Account` / `Database` 无 `Fn::GetAtt` 返回属性。
- `AccountType` 默认 `Super`，普通授权场景应显式 `Normal`。
- 集群属性名为 `VPCId`（VPC 全大写），个别资料写作 VpcId，以官方 Schema 为准。
- `DBVersion` 必须是字符串，不得写成数字。
- `Ref` 与 `Fn::GetAtt` 合法目标不同（见下节），不可合并。

## 模板编写通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的命名及未授权改动的部分必须保留。禁止固化测试题 ID 不代表可忽略当前用户的命名要求。本页示例一律使用占位符，不代表任何具体命名要求。
- `Ref` 与 `Fn::GetAtt` 的合法目标不同，须分别说明，不得合并为同一组合法目标：
  - `Ref`：可引用已声明资源、已声明参数，或支持的 ROS 伪参数（如 `ALIYUN::Region`）。
  - `Fn::GetAtt`：只能获取已声明资源的合法返回属性；不能把参数或伪参数当作被取属性的资源。
- 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力可以介绍，但应说明启用条件。
- 保留既有内容：资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 字段层级：常用嵌套字段写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 类型名核对：资源类型名必须以官方 ROS Schema 为准，不得凭 API/SDK 名称或相近名称推断；离线且禁止联网时无法确认的，应在交付中注明不确定性，并在允许时核对。
- 未确认字段：任务必需但本页未覆盖或取值不确定的字段，应查询目标官方 ROS Schema；无法确认时明确说明，不要臆测。
- 场景选择不能推广为产品的全局限制。

## 查询顺序、参数关联与校验

1. 先读本页；通用模板与参数问题读 ROS 公共 Wiki（见快速导航）。
2. 本页未覆盖的字段、版本差异、不确定的枚举或嵌套结构，在任务允许调用 API 时查询官方 Schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::POLARDB::<资源>"})`；无法确认时在交付中说明。
3. 控制台参数关联：需要控制台资源选择器的参数才在 `Parameters.<参数名>` 添加 `AssociationProperty`；普通取值参数（如 IP 白名单网段）保持普通 `String`，不添加 `AssociationProperty`。VPC 用 `ALIYUN::ECS::VPC::VPCId`，交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`，节点规格用 `ALIYUN::POLARDB::DBCluster::DBNodeClass`，已有集群 ID 用 `ALIYUN::POLARDB::DBCluster::DBClusterId`；不在公共 Wiki 高频表中的关联值按其指引用 `aliyun_doc_search` 查询。
4. 联动过滤：交换机参数可在 `Parameters.<参数名>.AssociationPropertyMetadata.VpcId` 写 `"${<VPC参数名>}"`；`RegionId` 可写 `"${ALIYUN::Region}"`，详见 template-parameters.md。
5. 敏感参数（如账号口令）设置 `NoEcho: true`，且不写入 `Outputs`。
6. 任务允许校验时，生成后用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 校验（TemplateURL 支持本地文件路径）；校验失败按“分析错误 → 按需查 GetResourceType Schema → 修复 → 重试”处理，避免盲目重复。

## 必要校验与适用边界

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型与属性名存在；必填与条件必填项齐备，未主动补齐可选默认值。
- 逻辑 ID 与用户指定一致；核对 `Ref` / `Fn::GetAtt` 目标均已声明且属性合法，`Fn::GetAtt` 属性属于对应资源；`Account` 与 `Database` 不得使用 `Fn::GetAtt` 取返回属性。
- 复用已有集群时不重复创建集群；私网场景核对未引入公网地址资源；白名单限定为实际应用网段。
- 账号/数据库授权顺序用 `DependsOn` 保证；口令不出现在 `Outputs`。
- 本页仅支持模板生成与离线校验层面的知识。可用区库存、引擎支持、交换机归属、网络连通性、权限以及部署与运行时健康未在此验证，由部署方核对。

## 官方来源

- `ALIYUN::POLARDB::DBCluster`：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbcluster>
- `ALIYUN::POLARDB::Account`：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-account>
- `ALIYUN::POLARDB::Database`：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-database>
- `ALIYUN::POLARDB::DBClusterEndpoint`：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpoint>
- `ALIYUN::POLARDB::DBClusterEndpointAddress`：<https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-polardb-dbclusterendpointaddress>

来源 URL 仅记录出处，供离线溯源，不访问网络。