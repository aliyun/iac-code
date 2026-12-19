# WAF 3.0 实例复用与栈生命周期

返回[Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于部署前已知账号存在 WAF3 实例（包括非 ROS 创建），需要决定复用还是新购，以及栈后续能否更新或删除该实例。事实依据为[ALIYUN::WAF3::Instance 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。新购后的计费、版本、订阅与地域见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)；模板字段与输出核对见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)；存量 WAF 2.0 与两代共存限制见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 先按存量状态选择复用路径

- 先核对账号内实际 WAF3 实例的状态、规格与已接入或计划接入的防护对象，再决定路径：状态、规格与防护对象可满足业务时，接入新防护对象复用该实例，不重复购买；不能满足业务，或调用方明确要求本栈唯一新建时，才新购。
- 这是业务前置判断，不由 `IgnoreExisting` 代替。`IgnoreExisting` 只描述 ROS 创建与栈生命周期行为，不能弥补规格不足、状态异常或账号售卖限制。
- 已知存量是 WAF 2.0 时，不能直接用本页的 WAF3 复用结论绕过同账号 2.0/3.0 不共存限制；先按旧版专题处理升级或迁移。

## 再核 IgnoreExisting 的条件语义

`IgnoreExisting` 为 Boolean，可选，官方属性表标注不允许更新。按官方资源文档逐项核对：

- `false`：ROS 执行唯一性检查；账号已有 WAF3 实例时创建报错。适合要求本栈唯一新建、且账号确无可用 WAF3 实例的场景。
- `true`：ROS 不检查唯一性；账号已有 WAF3 实例时忽略创建，不另购一套；如果该 WAF3 实例不是 ROS 创建的，实例在更新和删除阶段被忽略，本栈不能更新或删除它。
- 官方未描述 ROS 创建的既有 WAF3 实例在 `true` 下的更新/删除行为，不推断其生命周期；需要该结论时查官方资源文档或 ROS `GetResourceType`，仍无依据则标为未核实。
- `IgnoreExisting` 不是升级、退订、关闭或替换开关；退订、关闭与释放边界见购买专题「退订与关闭边界」。

## 可核对回答与操作边界

- 回答分两层：先给「复用还是新购」的业务结论，再给「栈能否更新/删除」的生命周期结论；两层都说明依据，不用其中一个结论替代另一个。
- 复用非 ROS 创建实例并设置 `true` 时，记录实际实例状态、创建方式与 `IgnoreExisting` 取值；不要同时要求栈更新或删除该实例，也不要把栈成功创建解释为栈已接管该实例。
- 需要修改或释放非 ROS 创建的复用实例时，在 WAF 侧或账号侧按对应官方操作处理，不把希望寄托在栈更新/删除；退订与关闭见购买专题。
- `false` 遇已有实例报错属账号与售卖侧信号，不是字段错误；不要改属性名、换代际或重试绕过。确需唯一新建且账号已有实例时，先处理业务上的复用或存量实例，再回到模板。

## 易错边界

- 只看 `IgnoreExisting: true` 就称为复用，未核对存量实例状态、规格与防护对象是否满足业务。
- 把 `false` 的唯一性报错当作模板错误，反复重试或修改无关字段。
- 期望 `true` 让栈更新/删除非 ROS 创建实例；官方明确该实例在更新和删除阶段被忽略。
- 把 `IgnoreExisting` 当作升级、退订、关闭或替换开关。
- 对 ROS 创建实例的更新/删除行为作无依据推断，或把 WAF 2.0 存量直接套用 WAF3 复用路径。
