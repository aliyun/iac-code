# 定义流水线并编排主机部署

本文说明 `ALIYUN::DEVOPS::Pipeline` 的采用时机、依赖与编排判断；字段完整定义以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline)为准。

## 何时采用

- 需要以基础设施即代码方式创建、更新云效流水线（构建、部署等阶段）时声明本资源。
- 复用已有流水线：直接使用既有流水线 ID，不在 ROS 中重复声明；同栈创建时声明本资源并导出 `PipelineId`。离线摘要未收录导入或接管存量流水线实例的属性，需要接管时先查官方资源定义，不要臆造字段。

## Content 的配置判断

- 必填属性：`Content`（YAML 格式的流水线描述，string）、`Name`（流水线名称，string）、`OrganizationId`（企业 ID，string，从云效访问链接获取）。
- `Content` 是字符串属性，不是 ROS 嵌套对象，不要拆成 map/list 结构。赋值方式按内容归属选择：复用既有流水线定义时经 `Ref` 引用 String 参数整体传入，模板不关心其内部结构；定义要随模板一起版本化时直接写 YAML 字符串字面量。两种方式都是给同一个字符串属性赋值。
- `Content` 内部的阶段/任务键名属于云效流水线 YAML 语法，离线材料未核实其结构；写入前到云效官方文档（入口：https://help.aliyun.com/zh/yunxiao/ ）核对，本文不提供固定 YAML 结构，也不得据 ROS schema 推断。
- 离线摘要未列出其他可选属性，也未提供 `Ref` 返回值；需要时先查官方资源定义，不臆造。

## 与主机组的编排

在同一模板中创建主机组与流水线，完成“构建后主机部署”：

1. 先声明 `ALIYUN::DEVOPS::HostGroup`（见[主机组专题](knowledge://clouds/aliyun/products/devops/host-group.md)），两资源共用同一企业 ID。
2. 已核实的 Pipeline 属性中没有直接指向主机组的字段；部署编排写在 `Content` 的 YAML 内。需要把主机组标识注入 YAML 时，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 取值，配合 `Fn::Sub` / `Fn::Join` 拼接进字符串，这会形成隐式创建依赖。注入位置与部署步骤键名属云效 YAML 语法，未核实前查云效官方文档，不得臆造。
3. `Content` 完全由外部参数提供、未引用主机组，而编排要求主机组先就绪时，用 `DependsOn` 显式声明创建顺序。
4. 可用输出属性为 `PipelineId`，与主机组的 `HostGroupId` 一样经 `Fn::GetAtt` 写入 Outputs 导出，或作为其他已声明资源的输入（须符合目标资源自身 schema 的属性路径与类型）。

## 易错边界

- 把 `Content` 当作 ROS 嵌套配置对象逐层展开，或据其内部 YAML 推断 ROS 层级。
- 臆造“主机组 ID”之类的 ROS 属性来衔接部署；衔接只发生在 YAML 文本内。
- `Content` 未引用主机组时误以为存在隐式依赖；此时顺序需 `DependsOn` 保证。
- `Fn::GetAtt` 的第一个元素必须是已声明资源的逻辑 ID，属性名须在该资源可用输出列表内；参数和伪参数不能作为被取属性的对象。
- 流水线按条件选择性创建时，`PipelineId` 输出须挂同一条件，见[多环境按需创建](knowledge://clouds/aliyun/products/devops/conditional-creation.md)。
