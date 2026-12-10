# 容器服务 Kubernetes 版（CS / ACK）

容器服务 Kubernetes 版（Container Service for Kubernetes，ACK）提供高性能可伸缩的容器应用管理服务，支持企业级 Kubernetes 容器化应用的生命周期管理（[ACK 产品文档](https://help.aliyun.com/zh/ack/)）。在 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）中，CS 资源覆盖集群创建、节点池配置与既有集群信息的只读查询。本页按场景选择资源并导航到专题。

## 核心选型

| 场景 | 资源类型 | 专题 |
| --- | --- | --- |
| 创建 ACK Serverless（ASK）集群，无需管理 ECS 节点 | `ALIYUN::CS::ASKCluster` | [创建 ASK Serverless 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md) |
| 创建托管集群、新建或挂接节点池，需要节点级规格、磁盘与扩缩控制 | `ALIYUN::CS::ManagedKubernetesCluster`、`ALIYUN::CS::ClusterNodePool` | [托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md) |
| 只读查询既有集群的节点池 ID 与详情 | `DATASOURCE::CS::ClusterNodePools` | [查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md) |
| 引用既有 VPC、交换机、集群等，或配置控制台选择器 | String 参数 + `Ref` / `Fn::GetAtt` | [引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md) |

选型要点：

- `DATASOURCE::` 资源只读取既有信息，不创建或修改资源；新建集群或节点池用 `ALIYUN::CS::` 资源，两者不能互相替代。
- ASK 集群没有节点计算配置属性；需要节点级规格、磁盘与扩缩控制时选托管集群加节点池。
- 集群规格 `ClusterSpec`：`ack.pro.small`（ACK Pro 专业托管版）、`ack.standard`（标准托管版，ASKCluster 的默认值），取值与差异见 [ASKCluster 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-askcluster)。

## 复用已有资源还是同栈新建

- 已有 VPC、交换机、安全组、密钥对、镜像等通过参数输入并以 `Ref` 引用，不在模板中重建，也不硬编码 ID；同栈新建时下游资源用 `Ref`/`Fn::GetAtt` 引用上游输出建立依赖。引用规则与控制台选择器见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 为已有集群挂接节点池时只声明节点池资源，`ClusterId` 引用既有集群输入，不新建集群与网络资源；是否新建资源、是否开放公网是场景选择，不是产品全局限制。
- 只为需求声明资源与属性：不要求节点池就不声明节点池资源；只写入必填、条件必填或明确要求的属性，不主动补齐可选默认值。

## 关键约束

- `Ref` 与 `Fn::GetAtt` 合法目标不同，必须分别判断；列表属性单值也保持列表结构，整型属性不带引号。规则与示例见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 字段类型、枚举、范围与嵌套层级以对应资源的官方 ROS 资源定义为最终依据，不凭字段名或 API/SDK 参数推断 ROS 结构；官方摘录中被截断的描述与枚举不是完整约束，常见示例不能当作校验白名单，落值前查官方定义，不推断缺失细节。
- 本页与专题覆盖模板编写与离线核对，不验证资源库存、账号权限、部署结果或运行时健康；离线校验通过不等同于部署验证。

## 通用导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、条件部署、常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label`、参数分组。

上述通用页在部分版本可能缺失；缺页时改用各专题内链接的官方 ROS 文档继续。
