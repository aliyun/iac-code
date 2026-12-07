# 容器镜像服务 ACR 企业版（CR）

本页是容器镜像服务 ACR 企业版的产品参考，读取地址为 `knowledge://clouds/aliyun/products/cr/cr.md`。适用于以 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）编排企业实例、命名空间、镜像仓库与 VPC 内网访问的模板生成与离线校验；不核验库存、权限、部署或运行时健康。实际地域支持、付费、额度与网络可达性需由部署方另行核验。

## 导航
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范（AssociationProperty、Label、分组）](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 本页章节：资源关系与引用标识、已有资源与新建资源、关键字段与条件约束（按资源类型）、引用与输出规则、易错差异、模板生成约束、必要校验与边界、官方来源。

## 资源关系与引用标识
层级：企业实例 → 命名空间（`ALIYUN::CR::Namespace`）→ 镜像仓库（`ALIYUN::CR::Repository`）。一个企业实例包含多个命名空间，一个命名空间包含多个镜像仓库。VPC 内网绑定（`ALIYUN::CR::InstanceVpcEndpointLinkedVpc`）直接作用于企业实例，是独立的网络配置，不属于仓库创建的一部分。

| 对象 | 引用标识 | 说明 |
|------|----------|------|
| 企业实例 | 实例 ID（`InstanceId`） | 同一实例的命名空间、仓库与 VPC 绑定都必须使用同一实例 ID |
| 命名空间 | 命名空间名称（`Namespace`） | `Properties.Namespace` 及同名返回值都是名称；`NamespaceId` 是另一个身份值，不能当作名称使用 |
| 镜像仓库 | 命名空间名称 + 仓库名称（`RepoName`） | `Properties.RepoNamespace` 使用命名空间名称，而非 `NamespaceId` |

仓库读写权限（RAM 授权）、镜像可见性（仓库 `RepoType`）与网络可达性（VPC 绑定与解析）是三个相互独立的条件，不能互相推断：创建私有仓库不会自动绑定 VPC；VPC 绑定不会发布镜像，也不会授予拉取权限。

## 已有资源与新建资源
- 复用已有企业实例：实例 ID 声明为输入参数（`Type` 为 `String`），命名空间、仓库、VPC 绑定的 `InstanceId` 用 `Ref` 引用；模板中不创建实例资源。
- 随栈新建企业实例：使用 `ALIYUN::CR::InstanceV2`（付费企业实例），按费用与版本要求选择 `PaymentType`、`InstanceType`、`Period` 与默认或自定义 OSS 存储；通过 `Fn::GetAtt` 读取 `InstanceId`，供下游命名空间、仓库、VPC 绑定使用。
- 复用已有命名空间：仓库的 `RepoNamespace` 直接填该命名空间的名称。
- 随栈新建命名空间：使用 `ALIYUN::CR::Namespace`；同栈仓库需要其名称时，用 `Fn::GetAtt` 取 `Namespace` 返回值（名称）。
- 复用已有网络时只声明绑定资源，不重复创建实例、命名空间、仓库或 VPC/交换机。是否新建资源由用户需求决定；某个场景的「只复用、不新建」选择不能推广为产品的全局限制。
- 适合供下游使用的输出：`InstanceV2` 的 `InstanceId`；`Namespace` 的 `Namespace`（名称，供 `RepoNamespace` 等按名称引用）与 `NamespaceId`（另一身份值）；`Repository` 的 `RepoId`；绑定资源的 `VpcId` 与 `VswitchId`。按下游实际需要选择名称或 ID，不要混用。

## 关键字段与条件约束
以下均为 ROS `Properties` 完整路径。不得凭字段名或 OpenAPI/SDK 参数名推断 ROS 层级；常用嵌套字段应写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。

### ALIYUN::CR::InstanceV2（新建付费企业实例）
- `Properties.PaymentType`、`Properties.InstanceType`、`Properties.Period`：按费用与版本要求选择。离线资料未完整列出其枚举、必填性与联动条件，任务必需时应查询官方 InstanceV2 schema 确认，无法确认则说明。
- `Properties.DefaultOssBucket`：可选布尔属性，仅适用于企业实例创建。
  - 显式选择默认 OSS Bucket 时设为 `true`，实例使用服务默认存储空间，无需提供自定义 Bucket。
  - 选择自定义 OSS Bucket 时设为 `false`，并通过 `Properties.CustomOssBucket` 指定存储空间名称，适用于需要使用自有存储空间的场景；此时 `CustomOssBucket` 为条件必填。
  - 用户未明确选择时不主动补齐该可选属性；用户明确选择（含选择默认）时把选择显式写入对应属性。
- 可引用输出：`InstanceId`（通过 `Fn::GetAtt`）。

### ALIYUN::CR::Namespace（命名空间）
- `Properties.InstanceId`：所属企业实例 ID。
- `Properties.Namespace`：必填，命名空间名称（是名称，不是 ID）。
- `Properties.AutoCreate`：布尔，控制是否自动创建镜像仓库；`false` 表示手工建仓。
- `Properties.DefaultVisibility`：枚举 `PUBLIC` / `PRIVATE`，控制自动创建的仓库的默认可见性，只作用于自动创建的仓库。显式指定命名空间默认可见性时，把所选枚举写入该属性。
- 可引用输出：`Namespace`（命名空间名称，与属性同名）与 `NamespaceId`（命名空间 ID，另一个身份值，不是名称）。
- 与 OpenAPI 的差异：`CreateNamespace` 使用 `AutoCreateRepo` 和已弃用的 `DefaultRepoType`；ROS 模板使用对应的 `AutoCreate` 和 `DefaultVisibility`。不要把 API/SDK 参数名照搬进 ROS。

### ALIYUN::CR::Repository（镜像仓库）
- `Properties.InstanceId`：所属企业实例 ID。
- `Properties.RepoNamespace`：必填，仓库所属命名空间的名称（使用名称，不是 `NamespaceId`）。引用同栈新建命名空间时取其名称返回值，最短局部示例：
  ```json
  {
    "RepoNamespace": {"Fn::GetAtt": ["<命名空间资源逻辑ID>", "Namespace"]}
  }
  ```
- `Properties.RepoName`：必填，仓库名称。
- `Properties.RepoType`：必填，仓库可见性，枚举 `PRIVATE` / `PUBLIC`。显式创建单个仓库时，用 `Repository` 的 `RepoType` 控制可见性，而不是命名空间的 `DefaultVisibility`。
- `Properties.Summary`：必填，仓库摘要。
- `Properties.TagImmutability`：可选布尔，标签不可变性，企业仓库可按需开启。
- 可引用输出：`RepoId`（仓库 ID，通过 `Fn::GetAtt`）；完整返回值列表以官方 schema 页为准。

### ALIYUN::CR::InstanceVpcEndpointLinkedVpc（VPC 内网访问）
用途：将企业实例的指定模块挂到已有同地域 VPC 与该 VPC 内的交换机，打通实例模块的内网访问。该资源不创建 VPC、交换机等网络资源。
- `Properties.InstanceId`：企业实例 ID。已有实例用 `Ref` 引用输入参数；随栈新建实例用 `Fn::GetAtt` 引用 `InstanceV2` 的 `InstanceId`。
- `Properties.VpcId`：已有 VPC ID，须与实例同地域。
- `Properties.VswitchId`：已有交换机 ID，须属于上述 VPC。精确拼写为 `VswitchId`（switch 的 s 小写），不要写成 `VSwitchId`。
- `Properties.ModuleName`：绑定的模块，枚举 `Registry` / `Chart`。
- `Properties.EnableCreateDNSRecordInPvzt`：布尔，控制是否为 VPC 自动写 PrivateZone 解析。用户已自管解析并明确要求关闭自动建解析时显式写入 `false`；明确要求自动建解析时写入 `true`。
- 各属性的必填/可选状态与默认值以官方 schema 为准；离线资料未覆盖的其余字段，任务必需时查询官方 schema。
- 可引用输出：`Fn::GetAtt` 可读取 `VpcId` 与 `VswitchId`，供下游输出或资源引用；完整返回值列表以官方 schema 页为准。
- 最短结构示例（占位符，非固定答案；逻辑 ID 与参数名按用户指定逐字使用，其余属性仅在用户要求或必填时补充）：
  ```json
  {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::CR::InstanceVpcEndpointLinkedVpc",
      "Properties": {
        "InstanceId": {"Ref": "<实例ID参数名>"},
        "VpcId": {"Ref": "<VPCID参数名>"},
        "VswitchId": {"Ref": "<交换机ID参数名>"},
        "ModuleName": "<Registry 或 Chart>",
        "EnableCreateDNSRecordInPvzt": "<Boolean，按用户解析要求填写>"
      }
    }
  }
  ```

## 引用与输出规则（通用约束）
- 用户明确指定的资源逻辑 ID 应逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID，不代表可以忽略当前用户的命名要求。
- `Ref` 可以引用：已声明资源、已声明参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；不能把参数或伪参数作为被取属性的资源。
- 这两个运算符的合法目标集合不同，不得合并为同一组或混用。
- 属性值来自输入时使用 `Ref` 参数名；来自资源输出时使用 `Fn::GetAtt`。
- 引用同栈新建命名空间时：需要名称（如填入 `RepoNamespace`）用 `Namespace` 返回值；需要 ID（如用于输出）用 `NamespaceId` 返回值，二者不可混用。
- `Outputs` 按用户指定的资源属性用 `Fn::GetAtt` 获取。用户指定了引用目标或输出属性时，即使知识库示例使用另一种有效写法，也按用户约束输出。

## 易错差异
- 名称与 ID：`RepoNamespace` 需要命名空间名称（`Namespace` 返回值），误填 `NamespaceId` 会导致引用语义错误；需要身份值的输出才用 `NamespaceId`。
- 可见性控制层级：命名空间的 `DefaultVisibility` 只影响自动创建的仓库；显式创建单个仓库的可见性由 `Repository` 的 `RepoType` 决定。
- VPC 交换机键拼写：本资源属性键是 `VswitchId`（小写 s）；而 ECS 交换机的 AssociationProperty 是 `ALIYUN::ECS::VSwitch::VSwitchId`（大写 S）。两处属不同上下文，不要混用。
- DNS 开关属性名：官方属性是 `EnableCreateDNSRecordInPvzt`（对应 PrivateZone）；`EnableCreateDNSRecordInACR` 等拼写不是官方 schema 属性，不得使用。在线元数据不可用时不得凭记忆猜测属性名。

## 模板生成约束
- 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的常用可选能力（如自动建仓、自动建解析、自定义 OSS 存储、标签不可变性）均已说明启用条件，仅在用户要求或条件满足时启用。
- 用户用文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户明确选择默认或自定义配套云服务（如 OSS Bucket）时，将选择写入对应 ROS 属性，回读时确认没有遗漏。
- 修改已有模板：保留用户未要求改动的全部内容；资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 参数元数据：`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。引用已有资源时常用 AssociationProperty：
  - 企业实例 ID：`ALIYUN::CR::Instance::InstanceId`
  - VPC ID：`ALIYUN::ECS::VPC::VPCId`
  - 交换机 ID：`ALIYUN::ECS::VSwitch::VSwitchId`
- 字段确认：任务必需但未确认的字段，生成前查询目标资源的官方 ROS schema（如用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`，或核对下方官方来源的 schema 页）；无法确认则在交付中说明，不得臆造。
- 工具临时失败（如 API 元数据暂不可用、域名解析失败）：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，不得把该 API 当作不支持，也不得因此改用未确认的字段名。

## 必要校验与边界
- 离线校验：模板 JSON 合法；`ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型与属性路径正确（尤其 `VswitchId`、`EnableCreateDNSRecordInPvzt`）；`Ref` / `Fn::GetAtt` 指向合法目标；必填属性（如 `Repository.Summary`）齐全；枚举取值合法。
- 回读确认：用户指定的逻辑 ID、参数名、属性引用及要求保留的内容逐项落实；逐个参数复核用户指定的元数据。
- 本页只支持模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源
- `ALIYUN::CR::InstanceV2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2
- `ALIYUN::CR::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-namespace
- `ALIYUN::CR::Repository`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-repository
- `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc
- `CreateNamespace` OpenAPI：https://help.aliyun.com/zh/acr/developer-reference/api-cr-2018-12-01-createnamespace