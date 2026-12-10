# 应用实时监控服务 ARMS 产品入口

应用实时监控服务 ARMS（Application Real-Time Monitoring Service）是阿里云应用性能管理（APM）类监控产品，可基于前端、应用、业务自定义等维度构建秒级响应的应用监控能力（[产品指南](https://help.aliyun.com/zh/arms/)）。在 ROS 模板中先判断“同栈创建新应用”还是“复用已有应用”，再选择资源类型并核对字段约束。

## 核心选型

| ROS 类型 | 适用判断 | 操作专题 |
| --- | --- | --- |
| `ALIYUN::ARMS::Rum` | 需要创建并管理真实用户监控（RUM）应用；端型由 `SiteType` 选择，Android 场景还受 `PackageName` 条件约束。 | [创建 RUM 应用](knowledge://clouds/aliyun/products/arms/create-rum-app.md) |
| `ALIYUN::ARMS::RetcodeApp` | 需要创建并管理前端监控/浏览器监控应用；不用于查询已有应用。 | [创建前端监控应用](knowledge://clouds/aliyun/products/arms/create-retcode-app.md) |
| `DATASOURCE::ARMS::XTraceApp` | 已有 XTrace 应用，栈内只需要按调用方提供的 `Pid` 读取信息。 | [查询已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md) |

## 创建与复用判断

- 需要新应用并由 ROS 管理生命周期时，选择 `ALIYUN::ARMS::Rum` 或 `ALIYUN::ARMS::RetcodeApp`；已有 XTrace 应用只需要引用属性时，选择 `DATASOURCE::ARMS::XTraceApp`。不要为了读取详情而创建替代应用，也不要用数据源承担创建、更新或删除职责。
- 三个类型之间没有已核对资料给出的必然依赖，无需为创建其中之一额外声明其他 ARMS 资源。`Pid` 不默认跨资源复用；只有确认目标对象相同且业务明确要求时，才把一方返回值用作另一方输入。
- `Tags`、`ResourceGroupId` 在 `Rum` 中是可写输入，在 `XTraceApp` 中是只读返回属性；`XTraceApp` 的 `Pid` 既是查询输入又是返回属性，输入写在 `Properties`，输出经 `Fn::GetAtt` 读取。
- 创建型资源和数据源资源的返回属性都只能通过 `Fn::GetAtt` 读取，不能写入 `Properties`。

## 共同边界

- 字段枚举、长度、条件必填和地域约束是具体 ROS 资源的字段级约束，不是 ARMS 产品全局限制，也不是资源栈所在地域的自动映射。
- 未在本入口展开的字段、嵌套结构或版本差异，先核对对应官方资源定义；需要实时 schema 时通过 ROS `GetResourceType` 查询，不要用 API/SDK 参数名推断 ROS 属性层级或取值。
- 只写必填、条件必填和业务要求的属性，不主动补齐未要求的可选默认值。模板结构与引用正确不代表账号已开通、目标地域可用、权限充足或部署成功。

## 官方资料

- [ARMS 产品指南](https://help.aliyun.com/zh/arms/)
- [`ALIYUN::ARMS::Rum` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)
- [`ALIYUN::ARMS::RetcodeApp` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)
- [`DATASOURCE::ARMS::XTraceApp` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)

## 相关导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
