# 无影云手机（CloudPhone）

无影云手机是一台运行在云端的虚拟手机，利用 ARM 服务器以及虚拟化技术为用户构建云上 Android 应用平台，用户基于电脑、手机等客户端以串流方式远程实时操控 Android 系统与应用（[官方产品简介](https://help.aliyun.com/zh/ecp/new-edition/)）。在 ROS 原生模板中，本产品知识覆盖云手机自定义镜像的创建与查询：把云手机实例的环境固化为可复用的镜像，或读取已有镜像的信息。

## 核心选型：创建新镜像还是查询已有镜像

- 需要从某台云手机实例的当前状态生成新的自定义镜像：用 `ALIYUN::CloudPhone::Image`，唯一必填输入是来源实例 `InstanceId`（实例 ID，不是镜像 ID）。前置依赖、命名约束与输出用法见[从云手机实例创建自定义镜像](knowledge://clouds/aliyun/products/cloudphone/create-image-from-instance.md)。
- 只需读取某个已有镜像的元数据或状态、不创建任何资源：用 `DATASOURCE::CloudPhone::Image`，唯一必填输入是 `ImageId`，只能按单个已存在的镜像 ID 查询。刷新策略、条件化读取与输出差异见[查询已有云手机镜像](knowledge://clouds/aliyun/products/cloudphone/query-existing-image.md)。
- 两者没有必然依赖：数据源的 `ImageId` 是查询输入，不是新镜像的创建来源；`ALIYUN::CloudPhone::Image` 不接受“来源镜像”输入。既要核对已有镜像又要创建新镜像时，分别声明两类资源、按需传递结果，场景见查询专题的“何时采用”。

## 关键约束与易错边界

- 资源必填 `InstanceId`（创建来源实例），数据源必填 `ImageId`（查询目标镜像），不可互换；不要把 `ImageId` 写进 `ALIYUN::CloudPhone::Image` 的 `Properties`。
- `Status` 只在数据源的输出列表中，`ALIYUN::CloudPhone::Image` 没有 `Status` 输出；`RefreshOptions` 只属于数据源，不是 `Image` 资源的属性。`Fn::GetAtt` 前按目标类型各自的输出列表核对，不要混用两份列表；即使输出与某个输入字段同名，也以输出列表为准。
- `Description`、`ImageName` 的长度与字符约束只适用于 `Image` 资源的输入属性；数据源的同名项是输出属性，不存在输入约束。
- 需要列表/过滤能力时，先查官方 ROS 数据源目录确认类型与字段，不得臆造过滤参数，也不要把该数据源当作“可用镜像列表”查询。

## 复用已有资源还是同栈创建

- 来源实例或目标镜像已存在：ID 由调用方参数传入，属性写 `{"Ref": "<参数名>"}`。
- 来源实例在同一模板内声明：直接 `Ref` 其逻辑 ID，或用 `Fn::GetAtt` 取其实例 ID 输出，形成隐式依赖，保证镜像在实例就绪后才创建。实例自身的资源类型与字段不在本目录覆盖范围，需要时查官方 ROS 资源目录确认，不得臆造类型名。

## 字段查证与能力边界

- 本页与专题未覆盖或有疑问的字段（如实例自身的资源类型、列表/过滤数据源、输出属性的语义与默认值），用 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)（`ResourceType` 设为目标类型）获取权威 schema，或查官方资源定义：[ALIYUN::CloudPhone::Image](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image)、[DATASOURCE::CloudPhone::Image](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image)。必填性与约束以官方 ROS schema 为准，不得凭 API/SDK 参数或记忆推断。
- 元数据或文档服务临时不可用，不代表资源或 API 不受支持；改用已核实的离线官方摘要并标注未确认项。
- 在线校验模板用 ROS [ValidateTemplate](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-validatetemplate)，它只对模板本身做校验；通过仅证明语法、结构与字段合法，不代表镜像库存、账号权限、可部署性或运行时健康已验证。校验服务临时不可用时如实说明未能完成在线校验，不得宣称校验通过。
- 资源引用、条件部署、常用函数与 `Outputs` 等通用 ROS 模板规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
