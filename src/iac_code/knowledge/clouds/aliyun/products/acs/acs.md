# 容器计算服务 ACS（Container Compute Service）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/acs/acs.md`。适用于阿里云容器计算服务 ACS 的原生 ROS JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）生成与离线校验，覆盖资源类型 `ALIYUN::ACS::Cluster` 与 `ALIYUN::ACS::ApplicationPod`。字段、类型、枚举、长度范围与输出按 ROS 官方资源文档和 `GetResourceType` 核对。本页仅支撑模板生成与离线校验结论，不宣称库存、权限、部署或运行时健康已验证。

导航：资源关系与典型场景 → Cluster 字段 → ApplicationPod 字段 → 引用与输出规则 → 通用模板规则 → 查询顺序与重试 → 易错差异 → 交付前校验 → 官方来源。

## 资源关系与典型场景

- `ALIYUN::ACS::Cluster` 创建 ACS 集群，`ALIYUN::ACS::ApplicationPod` 声明应用 Pod。两个资源可在同一个模板中声明。只有业务确实需要先后顺序时，才声明显式依赖。
- 在 Pod 资源上声明资源级 `DependsOn` 可以等待集群资源就绪。它与 `Type`、`Properties` 平级，值可以是资源逻辑 ID 或列表。
- 当前 `ApplicationPod` schema 未提供集群绑定属性。用 `DependsOn` 排序无法指定应用 Pod 的目标集群。需要向指定集群部署 Kubernetes 工作负载时，先确认支持指定该集群的交付方式与资源。
- 集群标识可经 `Fn::GetAtt` 取 `ClusterId`、`TaskId` 等已文档化输出用于模板 `Outputs`（完整清单见 Cluster 章节）。

以下模板演示同栈声明集群、应用 Pod 及输出集群 ID。镜像和集群名由调用方传入。若需要明确的创建顺序，可在 `ApplicationPod` 上设置 `"DependsOn": "AcsCluster"`。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ClusterName": {"Type": "String", "Label": {"en": "Cluster name", "zh-cn": "集群名称"}},
    "ContainerImage": {"Type": "String", "Label": {"en": "Container image", "zh-cn": "容器镜像"}}
  },
  "Resources": {
    "AcsCluster": {
      "Type": "ALIYUN::ACS::Cluster",
      "Properties": {"Name": {"Ref": "ClusterName"}}
    },
    "ApplicationPod": {
      "Type": "ALIYUN::ACS::ApplicationPod",
      "Properties": {
        "ComputeClass": "general-purpose",
        "ComputeQos": "default",
        "CpuCoreNumber": "1",
        "Image": {"Ref": "ContainerImage"},
        "Kind": "Deployment",
        "Memory": 2
      }
    }
  },
  "Outputs": {
    "ClusterId": {
      "Label": "集群 ID",
      "Value": {"Fn::GetAtt": ["AcsCluster", "ClusterId"]}
    }
  }
}
```

## ALIYUN::ACS::Cluster 字段

集群资源。下列属性均直接位于资源的 `Properties` 下，完整路径为 `ALIYUN::ACS::Cluster.Properties.<属性名>`。必填属性仅 `Name`；其余均为可选，按需启用，不主动补齐默认值。

必填属性：

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| Name | string | 集群名称；可用大小写字母、中文、数字、短划线（-）。 |

可选属性与约束（按需启用，不主动补齐）：

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| Addons | list | 集群安装的组件。 |
| ClusterSpec | string | 托管集群规格。专业托管为 `ack.pro.small`（默认），标准托管为 `ack.standard`。 |
| ComputeClass | string | 集群计算类；仅用作 `ZoneIds` 的参数查询条件，不参与实际创建。 |
| DeleteOptions | list | 删除选项，仅在删除资源时生效。 |
| DeletionProtection | boolean | 是否开启删除保护。开启后无法通过 ACK 控制台或 API 删除该集群。 |
| EndpointPublicAccess | boolean | 是否提供公网 API Server。默认 `false`，只创建私网 API Server。 |
| IpStack | string | 集群 IP 栈。 |
| IsEnterpriseSecurityGroup | boolean | 是否创建企业级安全组。服务说明中指定既有安全组时不生效。使用 Terway 的集群需要企业级安全组。当前 ROS 属性列表未提供对应的既有安全组 ID 入参。 |
| KubernetesVersion | string | Kubernetes 集群版本。 |
| LoadBalancerSpec | string | SLB 规格，可取 `slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large`。 |
| LoggingType | string | 日志类型；默认不使用日志服务；可设为 `SLS` 并联动 SlsProjectName。 |
| MaintenanceWindow | map | 维护窗口。 |
| PodPostpaidSpec | map | 询价用按量付费（后付费）Pod 规格。 |
| PodVSwitchIds | list | 选用 Terway 时必填。每个节点交换机所在可用区至少需一个独立的 Pod 交换机。 |
| ResourceGroupId | string | 资源组 ID。 |
| ServiceCidr | string | 服务网段，不得与 VPC 或容器网段冲突。系统自动创建 VPC 时，默认服务网段为 `172.19.0.0/20`。 |
| ServiceDiscoveryTypes | list | 长度 1–2。可配置 `CoreDNS` 或 `PrivateZone`，后者要求先开通 PrivateZone。默认关闭。 |
| SlsProjectName | string | SLS Project 名称；LoggingType 为 `SLS` 且本字段为空时自动创建新 Project。 |
| SnatEntry | boolean | 是否配置 SNAT，默认 `true`。已有 VPC 可访问公网时设为 `false`。无公网出口的已有 VPC 可通过开启 SNAT 获得公网访问。 |
| Tags | list | 集群标签。 |
| TimeZone | string | 时区。 |
| VSwitchIds | list | 交换机 ID 列表，长度 1–3。它与 `VpcId` 同时提供或同时省略。省略时系统自动创建。 |
| VpcId | string | VPC ID。 |
| ZoneIds | list | 可用区 ID 列表；长度 Min 1 / Max 5。 |

集群配置的嵌套层级：`Properties.Addons[i]` 是对象，`Name` 必填，`Config`、`Version`（字符串）与 `Disabled`（布尔值）按需填写。`Properties.Tags[i]` 的 `Key` 必填，`Value` 可选。`Properties.MaintenanceWindow` 和 `Properties.PodPostpaidSpec` 是对象，`Properties.DeleteOptions` 是对象列表。这些结构的其他字段及取值见官方资源文档。

可用输出属性（`Fn::GetAtt` 只能取下列已文档化属性，逐字使用）：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。

- `ClusterId` 为集群标识输出、`TaskId` 为创建任务标识，均可用于模板 `Outputs`；其余属性含义以官方文档为准。
- `PrivateUserKubConfig` 为官方摘要中的拼写（Kub 后无 e），与 `DefaultUserKubeConfig` 不同，引用时不得自行“纠正”。
- 不得使用上述清单之外的输出属性名。

## ALIYUN::ACS::ApplicationPod 字段

应用 Pod 资源。下列属性均直接位于资源的 `Properties` 下，完整路径为 `ALIYUN::ACS::ApplicationPod.Properties.<属性名>`。

必填属性（类型与枚举须严格一致）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| ComputeClass | string | 计算类；AllowedValues：`general-purpose` / `performance` / `gpu`。 |
| ComputeQos | string | 计算 QoS；AllowedValues：`default` / `best-effort`。 |
| CpuCoreNumber | string | 容器所需 CPU 核数；注意类型是 string 不是 number，引用参数对应 `Type: String`。 |
| Image | string | 容器镜像。 |
| Kind | string | 应用 Pod 类型；AllowedValues：`Job` / `CronJob` / `Deployment` / `StatefulSet`（区分大小写）。 |
| Memory | number | 容器所需内存，单位 GB；注意类型是 number，引用参数对应 `Type: Number`。 |

可选属性（按需启用，不主动补齐默认值）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| DiskConfig | map | 启用磁盘时必须提供 `Properties.DiskConfig.DiskCategory`（字符串）和 `Properties.DiskConfig.Size`（数值，MB）。ESSD 可另填 `Properties.DiskConfig.PerformanceLevel`（字符串，例如 `PL2`）。 |
| GpuCoreNumber | number | GPU 核数，使用 GPU 时适用。 |
| GpuModelSeries | string | GPU 型号系列，使用 GPU 时适用。 |
| GpuType | string | GPU 类型；官方默认 `nvidia.com/gpu`（属可选默认值，不主动补齐）。 |
| Replicas | number | 副本数；仅适用于 Kind 为 `Deployment` 或 `StatefulSet`。 |
| ZoneId | string | 应用 Pod 的可用区 ID。 |

输出与集群关联：

- 当前 `ApplicationPod` 的 ROS `GetResourceType` 返回空的 Attributes。需要将 `Ref` 用作输出时，应先确认该资源的主标识符语义。
- 需要通过集群输出核对集群 ID 时，对 `ALIYUN::ACS::Cluster` 使用 `Fn::GetAtt` 获取 `ClusterId`。

## 引用与输出规则

- 用户明确指定的资源逻辑 ID（及参数名、输出名）必须逐字保留；`Ref` / `Fn::GetAtt` / `DependsOn` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的逻辑 ID 均为占位符，不构成命名建议。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（以 ROS 官方文档为准）。示例：`{"Ref": "<参数逻辑ID>"}`。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性，且属性须在该资源的官方输出列表内；参数与伪参数不能作为被取属性的目标。示例：`{"Fn::GetAtt": ["<集群逻辑ID>", "TaskId"]}`。
- 上述两个运算符的合法目标不同，须分别适用，不得合并为同一组目标。
- 创建顺序依赖用资源级 `DependsOn`（值为其他资源逻辑 ID 或其列表）或经确认的合法属性引用表达；属性引用形成隐式依赖。

## 通用模板规则

1. 最小属性原则：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `DeletionProtection`、GPU 字段、`Replicas`）可以介绍，但须写明启用条件并满足后才使用。该原则同样适用于参数级可选元数据（`AssociationProperty`、`Label`）与模板级 `Metadata`（如 `ALIYUN::ROS::Interface` 的 `ParameterGroups`）：非用户要求不添加；其合法取值与结构不在本页核实范围，确需使用时先查 ROS 官方文档确认，不得凭记忆填写。
2. 每个资源显式声明 `Properties`。任务必需但未确认的字段：查询目标官方 schema（ROS GetResourceType 或官方文档）；无法确认时在交付中明确说明，不臆造属性名、枚举值、输出项、参数值或部署能力。
3. 参数类型匹配：通过 `Ref` 引用参数时，参数 `Type` 应与属性类型一致（如 `CpuCoreNumber` 对应 String 参数，`Memory` 对应 Number 参数）。
4. 条件创建：按参数取值控制资源或输出是否生效时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数引用参数，第二操作数为目标取值），并在资源与相关 `Outputs` 上声明对应 `Condition`。这是 ROS 通用机制，最短局部示例（占位符）：

   ```json
   {
     "Conditions": {
       "<条件名>": {"Fn::Equals": [{"Ref": "<参数逻辑ID>"}, "<允许取值>"]}
     }
   }
   ```

5. 写入未列出的嵌套字段前，查询目标资源的 schema，确认属性所属的配置对象或列表项。
6. 本页资源类型约束仅适用于涉及的 ACS 资源；修改既有模板时不据此删除非目标资源。用户指定的命名与未授权改动的部分必须保留；用户明确要求声明的参数、条件、资源与输出同样必须保留，不得因某条件暂未被资源或输出引用而擅自删除（逻辑 ID 规则见上节）。
7. 模板 `ROSTemplateFormatVersion` 为 `"2015-09-01"`。

## 查询顺序与临时失败重试

1. 先读本页已核实的字段摘要，再决定是否需要外部查询。
2. 任务必需但本页未确认的字段、版本差异或完整枚举，按以下顺序查询：① 资源 schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（ROS 资源类型为全局资源，任意地域查询结果相同，无需遍历地域）；② 语义补充用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；③ 摘要仍不足时用 `web_fetch` 获取官方完整文档。
3. 遇到 “API metadata … temporarily unavailable” 或 DNS 解析失败（如 `[Errno -3] Temporary failure in name resolution`）等临时错误：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，改以本页已核实摘要继续完成任务，并显式标注未确认项。不得把临时失败判定为 API 不受支持，也不得用其他产品的 schema 记忆填补空缺。
4. 网络不可用、环境未提供上述查询工具或无法确认 schema 时：仅依据已核实的离线知识交付，明确列出未确认项。

## 易错差异

- ACS 与 CS/ACK 字段不得混用：`ALIYUN::ACS::Cluster` 的名称属性是 `Name`；官方 ACS::Cluster 属性摘要未列出 `ClusterName`、`ClusterType`，不得凭其他产品（如 CS/ACK）或 API/SDK 参数记忆套用属性名，否则会产生非法属性。
- 类型陷阱：ApplicationPod 的 `CpuCoreNumber` 是 string、`Memory` 是 number（GB），二者类型不同、不得互换；`Replicas`、`GpuCoreNumber` 为 number。引用参数的类型不可混用，枚举值须逐字匹配。
- `Kind` 枚举区分大小写：`Job`、`CronJob`、`Deployment`、`StatefulSet`；`Replicas` 仅对 `Deployment`/`StatefulSet` 适用。
- `PrivateUserKubConfig` 拼写特殊（见 Cluster 输出列表），须逐字引用，不得改写为 KubeConfig。
- `ComputeClass` 同名不同义：在 Cluster 中可选、仅用于 `ZoneIds` 参数查询、不影响实际创建；在 ApplicationPod 中必填且受枚举 `general-purpose`/`performance`/`gpu` 约束，二者语义不同，不可混用。
- 参数元数据易错：`AssociationProperty` 与参数 `Type` 是不同字段，不得混用或把 `Type` 值直接当作 `AssociationProperty` 取值填写；其合法取值与 `Label`、模板 `Metadata` 的结构（如字符串与多语言映射）均不在本页核实范围，未经 ROS 官方文档确认不得凭记忆填写、互换或臆造。
- 条件必填：GPU 相关属性（`GpuCoreNumber`、`GpuModelSeries`、`GpuType`）仅在使用 GPU（如 ComputeClass 为 `gpu`）时填写；`SlsProjectName` 与 `LoggingType=SLS` 联动。
- 自备网络时成对填写 `VpcId` 和 `VSwitchIds`。启用 Terway 时检查 Pod 与节点交换机同区且各自独立。
- Pod 的 `Memory` 以 GB 为单位，`Properties.DiskConfig.Size` 以 MB 为单位。

## 交付前校验

1. 模板可解析为 JSON（如 Python `json.load`），`ROSTemplateFormatVersion` 为 `"2015-09-01"`；语法校验通过不等于 ROS 校验通过，更不代表可部署。
2. 资源类型拼写正确：`ALIYUN::ACS::Cluster`、`ALIYUN::ACS::ApplicationPod`；必填属性齐全，类型、枚举、列表长度符合上表约束。
3. 根据场景判断是否需要额外的创建顺序。若设置 `DependsOn`，核对它指向已声明的资源逻辑 ID。
4. `Ref` / `Fn::GetAtt` 目标分别符合各自合法目标规则；输出属性在对应资源官方列表内。
5. 条件规则满足（如 `Replicas` 与 `Kind` 的对应关系、GPU 字段适用条件、`SlsProjectName` 与 `LoggingType` 的联动）。
6. 未添加用户未要求的可选属性与参数/模板级可选元数据；用户要求声明的参数、条件、资源与输出齐全，暂未被引用的条件不擅自删除；未确认字段已查询官方 schema 或显式说明。
7. 如环境提供 ROS 模板校验能力（如 ValidateTemplate）则执行并如实报告结果；离线校验通过不等于部署、权限或运行时健康已验证。

## 官方来源

- ALIYUN::ACS::Cluster：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster
- ALIYUN::ACS::ApplicationPod：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod
- 属性、必填性、枚举及嵌套层级按 ROS 官方资源文档与当前 `GetResourceType` 核实。
