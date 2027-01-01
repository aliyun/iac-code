# 容器服务 Kubernetes 版（CS / ACK）

容器服务 Kubernetes 版（Container Service for Kubernetes，ACK）提供高性能可伸缩的容器应用管理服务，支持企业级 Kubernetes 容器化应用的生命周期管理（[ACK 产品文档](https://help.aliyun.com/zh/ack/)）。在 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）中，CS 资源覆盖集群创建、节点池配置、集群组件安装与既有集群信息的只读查询。本页按场景选择资源并导航到专题。

## 核心选型

| 场景 | 资源类型 | 专题 |
| --- | --- | --- |
| 创建 ACK Serverless（ASK）集群，无需管理 ECS 节点 | `ALIYUN::CS::ASKCluster` | [创建 ASK Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md) |
| 创建托管集群、新建或挂接节点池，需要节点级规格、磁盘与扩缩控制 | `ALIYUN::CS::ManagedKubernetesCluster`、`ALIYUN::CS::ClusterNodePool` | [托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md) |
| 集群已存在，由栈安装、更新或配置集群组件（不建集群、不管节点） | `ALIYUN::CS::ClusterAddons` | [为既有集群安装与更新组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md) |
| 只读查询既有集群的节点池 ID 与详情 | `DATASOURCE::CS::ClusterNodePools` | [查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md) |
| 引用既有 VPC、交换机、集群等，或配置控制台选择器 | String 参数 + `Ref` / `Fn::GetAtt` | [引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md) |

选型要点：

- `DATASOURCE::` 资源只读取既有信息，不创建或修改资源；新建集群或节点池用 `ALIYUN::CS::` 资源，两者不能互相替代。
- ASK 集群没有节点计算配置属性；需要节点级规格、磁盘与扩缩控制时选托管集群加节点池。
- 建集群时用集群资源的 `Addons` 选网络插件；集群建成后安装或更新组件用 `ALIYUN::CS::ClusterAddons`，它依赖已存在的集群，组件安装与集群创建不互相替代。目标集群与参数的显式绑定、必填参数声明、已装组件处置的互斥开关、条件部署与输出引用边界见[为既有集群安装与更新组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。
- 集群规格 `ClusterSpec` 可选 `ack.pro.small`（ACK Pro 专业托管版）或 `ack.standard`（标准托管版）。创建 ASK 集群时按部署需求显式选择规格。ASK 的缺省值在公开文档和 ROS schema 中有差异。见 [ASKCluster 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)与[创建 ASK Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。

## 复用已有资源还是同栈新建

- 已有 VPC、交换机、安全组、密钥对、镜像等通过参数输入并以 `Ref` 引用，不在模板中重建，也不硬编码 ID；同栈新建时下游资源用 `Ref`/`Fn::GetAtt` 引用上游输出建立依赖。引用规则与控制台选择器见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 为已有集群挂接节点池时只声明节点池资源，`ClusterId` 引用既有集群输入，不新建集群与网络资源；是否新建资源、是否开放公网是场景选择，不是产品全局限制。
- 只为需求声明资源与属性：不要求节点池就不声明节点池资源；只写入必填、条件必填或明确要求的属性，不主动补齐可选默认值。

## 关键约束

- `Ref` 与 `Fn::GetAtt` 合法目标不同，必须分别判断；列表属性单值也保持列表结构，整型属性不带引号。规则与示例见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 调用方资源声明句「〈名称〉对应／为／使用 CS 产品的某资源」的主语〈名称〉是资源逻辑 ID：即使是普通英文词（含「导出／交付」语义）也原样使用；句右只是类型指代（可能写简称），不是资源名。逻辑 ID 原样用于资源声明、下游引用与默认参数命名，不要当作输出名或跨栈导出名，也不要用类型简称派生替代；输出项字段与跨栈引用边界见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 调用方限定字段集合时，参数与资源只写被点名的字段；「必填、无默认值」用不写 `Default` 表达，不自行添加 `Description`、`Required` 等未要求字段。参数字段取舍见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 字段类型、枚举、范围与嵌套层级以对应资源的官方 ROS 资源定义为最终依据，不凭字段名或 API/SDK 参数推断 ROS 结构；官方摘录中被截断的描述与枚举不是完整约束，常见示例不能当作校验白名单，落值前查官方定义，不推断缺失细节。
- 查询顺序：本页选型 → 对应专题 → 官方资源定义或本地 ROS 资源元数据。专题中已标注官方来源的约束视为已核对，编写模板时不再为这些字段发起联网检索。网页抓取或文档搜索报 DNS/名称解析失败时按离线处理：不重试同一 URL，直接改用专题与本地元数据；元数据服务报“临时不可用”时可短候重试一次，仍失败按临时故障处理并改用本地元数据，不据此判定资源或 API 不受支持。本地元数据只在工作区与知识库目录内的已知路径按资源类型名精确取键，不用 `find /` 或跨源码目录 grep 全盘搜 schema，也不整份打印资源索引；未找到即以专题链接的官方定义为准。本地元数据与官方定义冲突时以官方定义为准，无法离线确认的字段标注为待核对。
- 本页与专题覆盖模板编写与离线核对，不验证资源库存、账号权限、部署结果或运行时健康；离线校验通过不等同于部署验证。

## 通用导航

- 使用 `ALIYUN::CS::ClusterApplication` 部署 Kubernetes 清单或判断删栈后哪些对象会保留，见[应用清单与删栈范围](knowledge://clouds/aliyun/products/cs/cluster-application-lifecycle.md)。
- 选择一次性 Job 的镜像，或排查启动后缺少命令、安装超时，见 [Job 运行依赖与验收](knowledge://clouds/aliyun/products/cs/job-runtime.md)。
- 用 Job 写入 Kubernetes Secret 并向下游发布证书或配置时，见[更新冲突与发布前检查](knowledge://clouds/aliyun/products/cs/secret-publication.md)。
- ACK Serverless（ASK）或 ECI Pod 通过 PVC 挂载 OSS，见 [ASK 静态卷的角色授权与排查](knowledge://clouds/aliyun/products/cs/ask-cluster.md)。
- 在托管 ACK 上免密挂载 OSS 静态卷或排查授权失败，见 [ossfs 1.0 挂载身份与 RRSA 信任条件](knowledge://clouds/aliyun/products/cs/oss-csi-rrsa.md)。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、条件部署、常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label`、参数分组。

上述通用页在部分版本可能缺失；缺页时改用各专题内链接的官方 ROS 文档继续。
