# 云效 DevOps（DEVOPS）

云效是阿里云的一站式 DevOps 平台，提供覆盖软件研发全生命周期的研发工具链与研发管理服务（[什么是云效](https://help.aliyun.com/zh/yunxiao/product-overview/what-is-cloud-effect)）。在 ROS 中，云效能力由两类资源承载：`ALIYUN::DEVOPS::Pipeline` 把流水线（构建、部署等阶段）固化为代码，`ALIYUN::DEVOPS::HostGroup` 管理主机部署的目标主机集合。本页给出产品用途、核心选型与关键约束，具体配置判断见各专题。

## 核心选型

- 只做 CI/CD 流程编排：声明 `ALIYUN::DEVOPS::Pipeline` 即可，流程本体写在 `Content` 的 YAML 文本（云效流水线语法）里，ROS 只负责创建流水线 → [定义流水线并编排主机部署](knowledge://clouds/aliyun/products/devops/pipeline.md)。
- 需要“构建后部署到 ECS 主机”：再配合 `ALIYUN::DEVOPS::HostGroup` 提供部署目标 → [创建主机组与圈选部署主机](knowledge://clouds/aliyun/products/devops/host-group.md)。
- 复用还是同栈创建：已有企业、服务连接、主机组或流水线时，把既有 ID 作为参数或写进 YAML 传给后续环节，不在 ROS 中重复声明；需要随环境栈一起创建、更新、销毁时才声明对应资源，并用 `Fn::GetAtt` 导出 `PipelineId` / `HostGroupId`。
- 同一模板服务多套环境、部分环境跳过创建云效资源：用 ROS `Conditions` 做选择性创建。这是 ROS 通用能力，不是云效的产品限制 → [多环境按需创建云效资源](knowledge://clouds/aliyun/products/devops/conditional-creation.md)。

## 关键约束

- 同企业：两类资源的 `OrganizationId` 均必填（string），为企业 ID，可从云效访问链接中获取；同一模板声明两者时应指向同一企业，建议引用同一参数。
- 服务连接须预先存在：`HostGroup` 的 `ServiceConnectionId` 为整数 ID，由调用方提供；离线 ROS 资源目录未收录创建服务连接的类型，默认按复用处理，确需新建先查官方 ROS 资源目录。类型与取值陷阱见主机组专题。
- 流水线与主机组没有 ROS 属性级关联：已核实的 `Pipeline` 属性不含主机组 ID，主机部署编排写在 `Content` 的 YAML 内或云效侧，不要臆造跨资源属性引用（注入与依赖写法见流水线专题）。
- 主机圈选方式、`Type`/`EcsType` 等“当前仅支持”类版本敏感取值与可选属性启用条件，见主机组专题；可导出输出与 `Content` 配置判断分别见对应专题。
- 本页约束仅覆盖这两类 DEVOPS 资源，不据此删除或限制模板中其他既有资源；本页只支撑模板结构与字段约束判断，不代表企业 ID、服务连接有效性、权限、库存或云端部署结果已验证。

## 字段核实入口

1. 先读本页与对应专题；通用 ROS 写法（常用函数、`DependsOn`、条件部署、Outputs Label）见 `knowledge://clouds/aliyun/products/ros/ros-template.md`，参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`、参数分组）见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。
2. 本地未覆盖或版本敏感的字段（枚举、列表项结构、`Ref` 返回值、其他部署模式的条件必选项）：查官方资源定义 [ALIYUN::DEVOPS::Pipeline](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)、[ALIYUN::DEVOPS::HostGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)，或调 ROS `GetResourceType`（`ResourceType` 传完整资源类型名）取实时 schema。
3. `Content` 内部的阶段/任务语法不在 ROS 资源文档范围内，写入前查云效官方文档（入口：https://help.aliyun.com/zh/yunxiao/ ）。
4. 离线环境无法核实字段时，按已核实字段编写并明确标注未核实项，不臆造字段、取值或嵌套结构，也不宣称已执行云端校验或部署。
