# 函数工作流 FnF

函数工作流 FnF（官方文档亦称云工作流 CloudFlow）用流程定义语言 FDL 描述业务流程，编排对函数计算等云服务的调用；流程执行时由服务扮演 RAM 角色调用相关服务 API（见[数据源文档 RoleArn 说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)）。FDL 语法见[流程定义语言 FDL 基本知识](https://help.aliyun.com/zh/document_detail/122492.html)。ROS 中通过两类资源使用：

- `ALIYUN::FNF::Flow`：创建并维护流程，必填 `Name`、`Definition`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow#concept-xsc-jmm-4fb)）。
- `DATASOURCE::FNF::Flow`：按名称只读查询已有流程，必填 `FlowName`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow)）。

## 核心选型：新建还是复用

- 流程需要随栈声明、创建和演进：用 `ALIYUN::FNF::Flow`。命名规则、更新限制与角色前置见[创建与更新流程](knowledge://clouds/aliyun/products/fnf/flow-create.md)。
- 流程已由控制台或其他栈创建，本栈只需读取其标识、定义或执行角色：用 `DATASOURCE::FNF::Flow`。接线方式、依赖顺序与刷新策略见[查询与复用已有流程](knowledge://clouds/aliyun/products/fnf/flow-query.md)。
- 同栈新建流程且只需要它的标识：直接对流程资源 `Fn::GetAtt` 取 `Id`，不必再建数据源；确需读回 `Definition`、`RoleArn` 等服务端属性时才加数据源，并按查询专题建立先创建后查询的依赖。
- 两者可在同一模板并存：新建一条流程，同时按名称查询另一条已有流程，输出中分别引用资源侧 `Id` 与数据源侧 `FlowId`。

## 会改变设计的关键约束

- `Name` 创建后不可修改，改名意味着新建流程；唯一性口径两处官方来源不一致，按更严格的账号内唯一命名，详见创建专题。
- `Definition` 是 String 类型的 FDL 文本，不是嵌套 JSON 对象；不要凭 FnF CreateFlow API/SDK 参数名推断 ROS 属性、输出或嵌套层级。
- 数据源查询目标必须已存在于同一阿里云账号、目标地域；查询只读，不创建、不修改流程。
- 资源侧与数据源侧输出属性名是两套体系，不可互换（如 `Id`/`FlowId`、`CreatedTime`/`CreateTime`）；数据源没有 `ExecutionMode` 输出，对照见查询专题。
- `ExecutionMode`（`Express`/`Standard`）与 `ExternalStorageLocation` 创建后不允许更新，执行模式等选型须一次到位，见创建专题。
- 流程执行依赖 RAM 角色时，`RoleArn` 只传入 ARN；角色存在性与授权充分性须另行确认，模板校验不覆盖，见创建专题。

## 查证与校验

未覆盖字段、模板结构校验入口与在线校验临时失败的处理见[字段查证与模板校验](knowledge://clouds/aliyun/products/fnf/flow-verify.md)。离线结构校验通过不代表流程存在、权限充分或部署成功。
