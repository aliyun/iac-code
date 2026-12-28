# ROS 资源栈事件通知

CreateStack 创建资源栈、CreateChangeSet 创建变更集时可以在请求中传 `NotificationURLs` 设置回调地址。Python SDK 对应 `notification_urls`。

直接调用 UpdateStack 更新或 DeleteStack 删除资源栈都不接受 `NotificationURLs` 入参。已配置通知的栈仍可能因这些操作产生通知。

操作已有栈前，用 GetStack 按 `StackId` 查看返回的 `NotificationURLs`。响应字段不能当作写入参数。没有可靠回调时，按栈 ID 查询操作状态。

## HTTP 回调与发布结果

普通 HTTP 回调通知资源栈状态，不保证逐个资源或每次状态变化都推送。开启自动回滚时，中间的创建或更新失败通知可能被过滤，不要等收到失败通知才处理回滚结果。

普通建栈和更新按操作区分终态，只有对应操作成功才能继续发布。

- 创建成功为 `CREATE_COMPLETE`，禁用回滚时失败为 `CREATE_FAILED`。创建回滚结束为 `CREATE_ROLLBACK_COMPLETE` 或 `CREATE_ROLLBACK_FAILED`。
- 更新成功为 `UPDATE_COMPLETE`，禁用回滚时失败为 `UPDATE_FAILED`。更新回滚结束为 `ROLLBACK_COMPLETE` 或 `ROLLBACK_FAILED`，两者都表示本次更新未成功。回滚完成只代表恢复完成。

收到回调或等待超时，用目标地域和栈 ID 调用 GetStack，核实本次操作及其状态。进行中继续跟踪，超时或无法确认时不要放行。

接口参考 [CreateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createstack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[DeleteStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-deletestack)、[GetStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstack)。
