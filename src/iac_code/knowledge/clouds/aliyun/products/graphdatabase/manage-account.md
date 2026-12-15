# 新建与维护 GDB 账号

## 何时采用

- 应用连接实例所需的数据库账号需要由栈统一创建、更新和释放时，用 `ALIYUN::GraphDatabase::Account`。
- 目标实例已经存在，或由同栈实例资源创建；本资源不创建实例，也不管理实例规格、白名单或数据导入。
- 账号已由控制台或其他栈创建、只需要读取详情时，不要重复创建，改用[查询已有 GDB 账号](knowledge://clouds/aliyun/products/graphdatabase/query-existing-account.md)。

## 依赖什么

- 必填输入为 `AccountName`、`AccountPassword`、`DbInstanceId`，可选输入为 `AccountDescription`；它们都是 `Properties` 下的顶层字符串，没有嵌套配置对象或列表项（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account)）。不要凭 GDB API/SDK 参数名推断 ROS 属性层级。
- 复用栈外实例时，实例 ID 由调用方参数传入；同栈创建实例时，可引用 `ALIYUN::GraphDatabase::DbInstance` 的 `Fn::GetAtt` 输出 `DbInstanceId`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-dbinstance)），引用本身形成创建顺序。实例自身的网络与规格前提另查该定义。
- 账号是连接实例的前提，但账号创建成功不等于可连接；官方入门流程把设置白名单、导入数据和登录列为独立步骤（[入门概览](https://help.aliyun.com/zh/gdb/getting-started/use-a-gdb-instance)）。排查“账号已建却连不上”时先查实例侧白名单与网络。
- 密码属于敏感输入：承载密码的参数可按用户要求设置 `NoEcho: true` 避免回显，写法见[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；不要在参数默认值里留明文密码。

## 服务端取值规则

官方 ROS 属性表对这些字段的约束列为“无”，不能据此认为没有长度或字符限制。下列规则来自 GDB 创建账号文档，需在传参前满足（[创建账号](https://help.aliyun.com/zh/gdb/user-guide/create-an-account)）：

- 账号名：以字母开头，由小写字母、数字或下划线（`_`）组成，长度 2~16 个字符，不能使用保留关键字。
- 密码：长度 8~32 个字符，必须包含大写字母、小写字母、数字、特殊字符四类中的至少三类；文档给出的特殊字符为 `!@#$%^&*()_+-=*`。
- 保留关键字清单未在该页列出；需要确认时查同一官方页或控制台创建账号对话框，不要自行编造黑名单或 ROS 校验字段。
- `AccountDescription` 对应备注说明，建议写有业务含义的内容，无唯一性要求；未被要求时不主动补齐，也不要用它承载唯一标识。

## 变更与凭证处理

- 官方定义中只有 `AccountPassword` 允许更新，密码轮换可通过更新栈完成；`AccountName`、`DbInstanceId`、`AccountDescription` 不允许更新（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account)）。
- 改名、换实例或改描述需按新建/迁移账号规划，并核对 ROS 变更预览与实际替换行为；旧账号失效会中断使用旧凭证的连接，应安排变更窗口并同步下游配置。
- 忘记密码或需要重新设置时，可通过控制台重置密码功能处理（[账号说明](https://help.aliyun.com/zh/gdb/user-guide/account-overview/)）；栈内改密码则走 `AccountPassword` 更新。
- 密码不是输出属性，不要写入 `Outputs`。需要输出账号名时使用入口列出的已确认 `Fn::GetAtt` 输出，不要假设 `Ref` 返回账号名；`AccountType` 的取值语义未展开，需要时查官方定义或 `GetResourceType`。

## 易错边界

- 把账号资源当成实例资源：实例缺失时创建账号会失败，实例侧结论以实例资源定义为准。
- 把 `AccountPassword` 或 `AccountDescription` 写进数据源的 `Properties`：前者不是数据源输入，后者在数据源侧只是输出。
- 同栈新建后立即查询却缺少依赖声明：依赖判断见[查询已有 GDB 账号](knowledge://clouds/aliyun/products/graphdatabase/query-existing-account.md)。
