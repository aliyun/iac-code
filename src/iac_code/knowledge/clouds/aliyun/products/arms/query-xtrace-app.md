# 查询已有 XTrace 应用

[返回应用实时监控服务 ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)

`DATASOURCE::ARMS::XTraceApp` 是只读数据源，按必填 `Pid` 读取已有 XTrace 应用信息，不创建、不更新、不删除应用（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)）。

## 何时采用

- 已知某个 XTrace 应用的 `Pid`，并需要在栈内读取 `CreateTime`、`Pid`、`ResourceGroupId`、`Tags` 或 `XTraceAppName`。
- 目标是复用已有应用信息，而不是为同一监控对象创建新应用。若目标不存在，应先在栈外完成创建或另行确认可创建该应用的 ROS 类型；本数据源不会补建应用。
- 需要创建新的 RUM 或前端监控应用时，分别改用 `ALIYUN::ARMS::Rum`、`ALIYUN::ARMS::RetcodeApp`；本数据源不能承担创建职责。

## 依赖与前提

- 查询目标必须在数据源求值前已经存在，`Pid` 必须指向该已有应用。`Pid` 可由调用方以字面值或已声明参数提供；本页不验证目标是否存在。
- 查询成功依赖目标应用可见性和调用方权限；模板引用正确不代表查询或部署一定成功。
- ARMS 服务开通与目标应用状态属于部署前提，本页不代为验证。

## 配置决策

- `Pid` 是唯一必填输入，写在资源 `Properties` 下。它表达查询条件，不是应用属性写入项。
- 可用返回属性为 `CreateTime`、`Pid`、`ResourceGroupId`、`Tags`、`XTraceAppName`。需要输出这些值时使用 `Fn::GetAtt` 指向该数据源资源。
- 资源定义列出 `RefreshOptions` 可取 `Always`、`Never`。已给语义中，`Never` 指栈更新时不刷新数据源资源；`Always` 的完整语义与默认值未在官方摘要中展开。需要精确更新语义时核对[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)。
- 返回 `Tags` 的嵌套结构未在官方摘要中展开；需要解析标签字段时先查 schema，不在模板中猜测嵌套路径。

## 易错边界

- 可写属性只有 `Pid` 与 `RefreshOptions`；`CreateTime`、`ResourceGroupId`、`Tags`、`XTraceAppName` 是只读返回属性，不能写入 `Properties`。
- `Pid` 同时出现在输入和返回属性中，但层级不同：`Properties.Pid` 是查询条件，`Fn::GetAtt` 取到的 `Pid` 是查询结果。输出返回值时不要写成对参数或输入字段的直接引用。
- `Tags`、`ResourceGroupId` 在 `Rum` 中是可写输入，在本数据源中是只读输出，方向相反，勿混用。
- 未覆盖字段、返回结构或版本差异以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)为准。
