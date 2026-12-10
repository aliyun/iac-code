# 云效 DevOps（DEVOPS）

云效是阿里云的一站式 DevOps 平台，提供覆盖软件研发全生命周期的研发工具链与研发管理服务，支持公共云、专有云等多种部署形态（[什么是云效](https://help.aliyun.com/zh/yunxiao/product-overview/what-is-cloud-effect)）。在 ROS 模板中，云效资源用于声明式创建流水线、主机部署目标（主机组）、集中管理的变量组，以及为已有流水线建立变量组关联，替代控制台手工配置。本页只做选型与导航，配置判断进对应专题；通用 ROS 模板写法见 [ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据规范见 [模板参数专题](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 资源选型

- `ALIYUN::DEVOPS::Pipeline`：创建云效流水线，构建、部署等阶段的编排写在 `Content` 属性承载的 YAML 文本内（string 属性，不是 ROS 嵌套对象），必填 `Content`、`Name`、`OrganizationId`。已核实属性中没有直接指向主机组或变量组 ID 的属性，跨资源编排不要臆造 ROS 属性引用；已有流水线只需挂接变量组时不要重建，改用 `PipelineRelations`。创建与主机部署编排见[流水线创建与主机部署编排](knowledge://clouds/aliyun/products/devops/pipeline-host-deploy.md)；[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)。
- `ALIYUN::DEVOPS::HostGroup`：创建主机组，即主机部署的目标主机集合，供流水线主机部署使用，必填 `Name`、`OrganizationId`、`ServiceConnectionId`，依赖调用方提供已有服务连接。当前仅支持 ECS 主机；类型约束与纳管主机的方式见[流水线创建与主机部署编排](knowledge://clouds/aliyun/products/devops/pipeline-host-deploy.md)；[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)。
- `ALIYUN::DEVOPS::VariableGroup`：创建变量组，集中管理一组变量供多条流水线复用，必填 `Name`、`OrganizationId`、`Variables`（变量信息列表）。变量组只承载变量，不自动对任何流水线生效，需经 `PipelineRelations` 关联；敏感变量有变量级加密与参数不回显两种处理手段。配置与敏感值处理见[变量组管理与流水线关联](knowledge://clouds/aliyun/products/devops/variable-group-relations.md)；[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup)。
- `ALIYUN::DEVOPS::PipelineRelations`：为一条已存在的流水线建立关联关系，当前仅支持关联变量组，必填 `OrganizationId`、`PipelineId`、`RelObjectIds`、`RelObjectType`。它只表达关联，不创建流水线或变量组本身，目标对象须已存在或由同栈资源先创建。复用与同栈组合见[变量组管理与流水线关联](knowledge://clouds/aliyun/products/devops/variable-group-relations.md)；[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipelinerelations)。

## 关键约束与操作判断

- 同一企业：四类资源的 `OrganizationId` 均为企业 ID（string），可从云效访问链接（如 `https://devops.aliyun.com/organization/【OrganizationId】`）获取；同一模板中应指向同一企业，可共用一个参数，`PipelineRelations` 的企业 ID 应指向目标流水线所属企业。
- 复用已有 vs 同栈创建：已有流水线、变量组、主机组由调用方提供 ID，不重复声明；同栈创建时用 `Fn::GetAtt` 传递 ID 并形成隐式创建依赖，`DependsOn` 只约束创建顺序，不会自动填充 ID。服务连接只能复用已有（本次离线资料未收录创建服务连接的 ROS 资源类型，如需创建先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)）。
- 跨资源接线：主机部署编排在 `Content` 的 YAML 内（云效流水线语法）；变量组在 ROS 层经 `PipelineRelations` 关联。两条路径都不要改写成 `Pipeline` 上不存在的属性。
- 可导出输出：`Pipeline` → `PipelineId`、`HostGroup` → `HostGroupId`、`VariableGroup` → `VariableGroupId`，经 `Fn::GetAtt` 获取，逐资源对应、不得跨资源取属性；`PipelineRelations` 官方可用输出属性为空，不要对它写 `Fn::GetAtt`。
- 版本敏感：`EcsType`、`Type`、`RelObjectType` 等“当前仅支持”类约束为当前文档记载，可能随版本变化，交付前如有疑问以官方 schema 为准，不推广为产品永久限制。

## 校验边界与查询入口

本页与专题只支撑模板生成与离线校验，不证明企业 ID、服务连接有效性、权限、库存、云端部署或运行时健康。官方文档未覆盖的内容（如 `Content` 内部的 YAML 语法细节、`RelObjectIds` 元素细节、各资源 `Ref` 返回值语义、服务连接的创建方式）先查对应官方资源文档或云效帮助中心，或用 ROS `GetResourceType`（`ResourceType` 传完整类型名）核实；无法确认时明确说明缺口，不臆造字段、嵌套结构或枚举，也不把示例取值当作完整枚举。`GetResourceType` 或文档服务临时不可用不代表资源类型不受支持，按已核实字段交付并标注未核实项。

`AssociationProperty`、`NoEcho` 等参数级字段位于 `Parameters` 下对应参数定义内，不写在资源 `Properties` 下；通用函数、`DependsOn`、条件部署与 Outputs 写法见上文 ROS 专题链接。
