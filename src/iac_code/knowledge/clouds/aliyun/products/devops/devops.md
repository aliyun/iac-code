# 云效 DevOps 资源编排

云效是阿里云的一站式 DevOps 平台，覆盖软件研发与持续交付过程。ROS 可以声明流水线、部署主机组和变量组，但资源创建成功不代表流水线任务已配置完整或运行成功。产品能力见[云效产品概述](https://help.aliyun.com/zh/yunxiao/product-overview/what-is-cloud-effect)。

## 选择复用还是同栈创建

- 已有流水线、主机组或变量组继续由云效维护时，使用调用方提供的现有 ID，不为复用对象重复声明 ROS 资源。需要随栈创建并由模板维护其定义时，再声明对应资源。
- 同栈创建后，分别通过 `Fn::GetAtt` 获取 `PipelineId`、`HostGroupId`、`VariableGroupId`。协同资源应选择同一目标云效企业；`OrganizationId` 是企业 ID，可从云效访问链接获取，仅仅填写相同值并不会建立流水线与主机组、变量组的关联。
- 通用函数、依赖和条件写法见 [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数及元数据见 [ROS 模板参数指南](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## ALIYUN::DEVOPS::Pipeline

用于在云效企业中创建流水线。`Content`、`Name`、`OrganizationId` 为必填属性；`Content` 是包含 YAML 流水线描述的字符串，不是 ROS map 或 list。`PipelineId` 可通过 `Fn::GetAtt` 输出。`Name` 和 `Content` 允许更新，`OrganizationId` 不允许更新。字段定义以 [Pipeline 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)为准。

该资源没有直接接收 `HostGroupId` 或 `VariableGroupId` 的 ROS 属性；关联应写入经核实的 `Content` YAML 或云效侧配置。内联与外部定义的取舍、隐式依赖和显式顺序见[配置云效流水线](knowledge://clouds/aliyun/products/devops/pipeline-configuration.md)。

## ALIYUN::DEVOPS::HostGroup

用于创建供流水线主机部署使用的目标主机集合。`Name`、`OrganizationId`、`ServiceConnectionId` 为必填属性，其中 `ServiceConnectionId` 是现有服务连接的 integer ID；经 `Number` 参数传入时也必须解析为整数。`HostGroupId` 可通过 `Fn::GetAtt` 输出。除 `Name` 外，企业、服务连接及目标选择字段均不允许更新。详见 [HostGroup 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)。

明确列出机器、按 ECS 标签选择及环境绑定会影响部署目标；`MachineInfos` 列表项、标签数量限制和变更边界见[配置主机组与部署目标](knowledge://clouds/aliyun/products/devops/host-group-deployment.md)。

## ALIYUN::DEVOPS::VariableGroup

用于创建可由流水线配置引用的变量组。`Name`、`OrganizationId`、`Variables` 为必填属性，`Description` 可选；`VariableGroupId` 可通过 `Fn::GetAtt` 输出。`Name`、`Variables` 和 `Description` 允许更新，`OrganizationId` 不允许更新。详见 [VariableGroup 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup)。

每个变量项都要求 `name`、`value` 和 `isEncrypted`，三者的类型以及敏感值处理见[管理变量组与敏感值](knowledge://clouds/aliyun/products/devops/variable-groups.md)。

## 条件与校验边界

按条件创建资源时，读取该资源属性的 `Outputs` 条目应使用相同的 `Condition`，避免条件不成立时引用不存在的资源；条件语法见 [ROS Conditions 文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。`DependsOn` 与引用函数的区别见 [ROS 模板文档](https://help.aliyun.com/zh/ros/user-guide/template/)。

独立模板校验仍须照常执行。ROS 模板可解析不代表 `Content` 内部的 YAML 合法，两者应分别检查；离线字段校验也不能证明企业或服务连接有效、权限充足、主机存在、云端校验通过、部署成功或运行时健康。缺少当前字段定义或流水线 YAML 语法时，应查询对应官方文档或资源 schema，不根据字段名推测取值和关联关系。
